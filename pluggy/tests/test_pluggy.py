import json
from decimal import Decimal
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from urllib.parse import parse_qs, urlparse

from core.agendador import rodar_uma_vez
from core.testes_privacidade import PrivacidadeMixin
from financas.models import Categoria, Conta, Divisao, Lancamento
from pluggy import cliente
from pluggy.models import ConexaoPluggy
from pluggy import sync as sync_mod
from pluggy.sync import atualizar, sincronizar

FIX = Path(__file__).parent / "fixtures"
ITEM = "11111111-1111-4111-8111-111111111111"
User = get_user_model()


def fx(nome):
    return json.loads((FIX / nome).read_text())


class Resp:
    def __init__(self, dados, status=200):
        self._d, self.status_code = dados, status

    def json(self):
        return self._d


class Api:
    """requests.request/post falsos, montados com as fixtures; guarda as chamadas."""
    def __init__(self, contas="contas.json", item="item.json", transacoes=None, trocar=None):
        self.contas, self.item, self.trocar = contas, item, trocar or {}
        self.transacoes = transacoes or {"aaaaaaaa-0000-4000-8000-000000000001": ("transacoes_p1.json", "transacoes_p2.json"),
                                         "aaaaaaaa-0000-4000-8000-000000000002": ("transacoes_cartao.json",)}
        self.chamadas = []

    def fx(self, nome):
        return self.trocar.get(nome) or fx(nome)

    def post(self, url, **kw):
        self.chamadas.append(("POST", url, kw))
        return Resp({"apiKey": "chave-secreta"})

    def request(self, metodo, url, **kw):
        self.chamadas.append((metodo, url, kw))
        u = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        q.update(kw.get("params") or {})
        if u.path.startswith("/items/"):
            return Resp(self.fx(self.item))
        if u.path == "/accounts":
            return Resp(self.fx(self.contas))
        if u.path == "/v2/transactions":
            paginas = self.transacoes[q["accountId"]]
            return Resp(self.fx(paginas[1 if q.get("after") else 0]))
        raise AssertionError(url)

    def __enter__(self):
        self.ps = [mock.patch("pluggy.cliente.requests.request", side_effect=self.request),
                   mock.patch("pluggy.cliente.requests.post", side_effect=self.post)]
        for p in self.ps:
            p.start()
        return self

    def __exit__(self, *a):
        for p in self.ps:
            p.stop()


@override_settings(PLUGGY_CLIENT_ID="cid", PLUGGY_CLIENT_SECRET="csecret")
class Base(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12)
        self.b = User.objects.create_user("b", password="x" * 12)
        self.cx = ConexaoPluggy.objects.create(dono=self.a, item_id=ITEM)
        self.desde = date(2026, 11, 1)


class Sincronizacao(Base):
    def test_sincronizar_duas_vezes_nao_duplica(self):
        with Api():
            self.assertEqual(sincronizar(self.cx, self.desde), 3)
            self.assertEqual(sincronizar(self.cx, self.desde), 0)
        self.assertEqual(Lancamento.objects.count(), 3)

    def test_conta_importada_e_pessoal_do_dono(self):
        with Api():
            sincronizar(self.cx, self.desde)
        self.assertEqual(set(Conta.objects.values_list("dono", "visibilidade")), {(self.a.id, "pessoal")})

    def test_sinal_define_tipo_valor_absoluto_e_categoria(self):
        with Api():
            sincronizar(self.cx, self.desde)
        l = {x.descricao: x for x in Lancamento.objects.all()}
        self.assertEqual((l["Supermercado Bom Preço"].tipo, l["Supermercado Bom Preço"].valor, l["Supermercado Bom Preço"].categoria.nome),
                         ("saida", Decimal("45.90"), "Mercado"))
        self.assertEqual((l["Salário"].tipo, l["Salário"].categoria.nome), ("entrada", "Renda"))
        self.assertEqual(l["Pix amigo"].categoria.nome, "Outros")
        self.assertEqual(l["Salário"].criado_por, self.a)

    def test_saldo_da_conta_bate_com_o_do_banco(self):
        from financas.calculo import saldo_conta
        with Api():
            sincronizar(self.cx, self.desde)
            sincronizar(self.cx, self.desde)
        self.assertEqual(saldo_conta(Conta.objects.get()), 1000.50)

    def test_cartao_compra_positiva_e_saida_com_dias_da_fatura(self):
        with Api(contas="contas_cartao.json"):
            self.assertEqual(sincronizar(self.cx, self.desde), 2)
        c = Conta.objects.get()
        self.assertEqual((c.tipo, c.dia_fechamento, c.dia_vencimento), ("cartao", 10, 17))
        self.assertEqual(sorted(Lancamento.objects.values_list("tipo", flat=True)), ["entrada", "saida"])

    def test_resync_atualiza_valor_mas_guarda_categoria_e_divisao(self):
        with Api():
            sincronizar(self.cx, self.desde)
        l = Lancamento.objects.get(descricao="Supermercado Bom Preço")
        cat = Categoria.objects.get(nome="Lazer")
        l.categoria = cat
        l.save()
        Divisao.objects.create(lancamento=l, parte_outro=20)
        conta = l.conta
        conta.nome, conta.visibilidade = "Nome antigo", "casal"
        conta.save()
        p1 = fx("transacoes_p1.json")
        p1["results"][0].update(amount=-30, description="Mercado editado")
        with Api(trocar={"transacoes_p1.json": p1}):
            self.assertEqual(sincronizar(self.cx, self.desde), 0)
        l.refresh_from_db()
        self.assertEqual((l.valor, l.descricao, l.categoria, l.divisao.parte_outro), (30, "Mercado editado", cat, Decimal("13.07")))
        conta.refresh_from_db()
        self.assertEqual((conta.nome, conta.visibilidade), ("Conta Sandbox", "casal"))  # nome atualiza, visibilidade não

    def test_conta_de_outro_dono_da_erro_e_nao_importa(self):
        Conta.objects.create(dono=self.b, nome="x", pluggy_id="aaaaaaaa-0000-4000-8000-000000000001")
        with Api():
            self.assertIsNone(atualizar(self.cx))
        self.cx.refresh_from_db()
        self.assertEqual((self.cx.status, self.cx.erro), ("erro", "Esta conexão tem contas de outra pessoa."))
        self.assertEqual(Lancamento.objects.count(), 0)

    def test_transferencia_convertida_pelo_usuario_sobrevive_ao_resync(self):
        with Api(contas="contas_ambas.json"):
            sincronizar(self.cx, self.desde)
        l = Lancamento.objects.get(descricao="Supermercado Bom Preço")
        cartao = Conta.objects.get(tipo="cartao")
        l.tipo, l.conta_destino = "transferencia", cartao
        l.save()
        p1 = fx("transacoes_p1.json")
        p1["results"][0]["amount"] = -50
        with Api(contas="contas_ambas.json", trocar={"transacoes_p1.json": p1}):
            self.assertIsNotNone(atualizar(self.cx))
        l.refresh_from_db()
        self.assertEqual((l.tipo, l.conta_destino, l.valor), ("transferencia", cartao, 50))
        self.cx.refresh_from_db()
        self.assertEqual(self.cx.status, "ok")

    def test_pagamento_de_fatura_vira_transferencia_do_banco_para_o_cartao(self):
        with Api(contas="contas_ambas.json", transacoes={"aaaaaaaa-0000-4000-8000-000000000001": ("transacoes_pgto_banco.json",),
                                                          "aaaaaaaa-0000-4000-8000-000000000002": ("transacoes_pgto_cartao.json",)}):
            self.assertEqual(sincronizar(self.cx, self.desde), 2)  # pagamento no banco + Padaria; o lado do cartão é ignorado
            self.assertEqual(sincronizar(self.cx, self.desde), 0)
        banco, cartao = Conta.objects.get(tipo="corrente"), Conta.objects.get(tipo="cartao")
        p = Lancamento.objects.get(descricao="Pagamento fatura")
        self.assertEqual((p.tipo, p.conta, p.conta_destino, p.valor), ("transferencia", banco, cartao, 150))
        self.assertFalse(Lancamento.objects.filter(descricao="Pagamento recebido").exists())
        from financas.calculo import saldo_conta, total_fatura
        self.assertEqual(total_fatura(cartao, 2026, 12), 40)  # o pagamento não entra na fatura nem como gasto
        self.assertEqual(saldo_conta(banco), Decimal("1000.50"))

    def test_pagamento_sem_cartao_unico_e_ignorado(self):
        with Api(transacoes={"aaaaaaaa-0000-4000-8000-000000000001": ("transacoes_pgto_banco.json",)}):
            self.assertEqual(sincronizar(self.cx, self.desde), 0)  # nenhum cartão importado: não importa
        self.assertEqual(Lancamento.objects.count(), 0)

    def test_divisao_escala_proporcionalmente_quando_o_valor_muda(self):
        with Api():
            sincronizar(self.cx, self.desde)
        l = Lancamento.objects.get(descricao="Supermercado Bom Preço")  # 45,90
        Divisao.objects.create(lancamento=l, parte_outro=Decimal("22.95"))
        p1 = fx("transacoes_p1.json")
        p1["results"][0]["amount"] = -20
        with Api(trocar={"transacoes_p1.json": p1}):
            sincronizar(self.cx, self.desde)
        l.refresh_from_db()
        self.assertEqual((l.valor, l.divisao.parte_outro), (20, Decimal("10.00")))  # 22,95 * 20/45,90 = 10,00

    def test_divisao_some_com_aviso_quando_deixa_de_ser_saida(self):
        with Api():
            sincronizar(self.cx, self.desde)
        l = Lancamento.objects.get(descricao="Supermercado Bom Preço")
        Divisao.objects.create(lancamento=l, parte_outro=Decimal("10"))
        p1 = fx("transacoes_p1.json")
        p1["results"][0]["amount"] = 45.9
        with Api(trocar={"transacoes_p1.json": p1}):
            atualizar(self.cx)
        self.assertFalse(Divisao.objects.exists())
        self.cx.refresh_from_db()
        self.assertIn("Um gasto dividido mudou no banco e deixou de ser dividido: Supermercado Bom Preço (05/11/2026)", self.cx.avisos)
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/financas/conexoes/"), "deixou de ser dividido")

    def test_aviso_nao_grava_se_a_sincronizacao_falha(self):
        with Api():
            sincronizar(self.cx, self.desde)
        l = Lancamento.objects.get(descricao="Supermercado Bom Preço")
        Divisao.objects.create(lancamento=l, parte_outro=Decimal("10"))
        p1 = fx("transacoes_p1.json")
        p1["results"][0]["amount"] = 45.9
        with Api(trocar={"transacoes_p1.json": p1}), mock.patch("pluggy.sync._upsert_lancamento", wraps=sync_mod._upsert_lancamento) as m:
            m.side_effect = [mock.DEFAULT, RuntimeError("x")]
            with self.assertLogs("pluggy.sync", "ERROR"):
                atualizar(self.cx)
        self.cx.refresh_from_db()
        self.assertEqual(self.cx.avisos, "")

    def test_erro_no_meio_desfaz_tudo(self):
        with Api(), mock.patch("pluggy.sync._upsert_lancamento", side_effect=[True, RuntimeError("x")]), \
                self.assertLogs("pluggy.sync", "ERROR"):
            self.assertIsNone(atualizar(self.cx))
        self.assertEqual((Lancamento.objects.count(), Conta.objects.count()), (0, 0))
        self.cx.refresh_from_db()
        self.assertEqual(self.cx.status, "erro")

    def test_consentimento_expirado_vira_erro_com_mensagem(self):
        with Api(item="item_expirado.json"):
            self.assertIsNone(atualizar(self.cx))
        self.cx.refresh_from_db()
        self.assertEqual(self.cx.status, "erro")
        self.assertIn("Reconecte", self.cx.erro)
        self.assertIsNotNone(self.cx.consentimento_expira_em)

    def test_ok_grava_status_e_consentimento(self):
        with Api():
            self.assertEqual(atualizar(self.cx), 3)
        self.cx.refresh_from_db()
        self.assertEqual((self.cx.status, self.cx.erro), ("ok", ""))
        self.assertEqual(self.cx.consentimento_expira_em.date(), date(2027, 11, 30))
        self.assertIsNotNone(self.cx.ultima_sync)


class Cliente(TestCase):
    def test_requisicoes_com_timeout_e_chave_no_cabecalho(self):
        with Api() as api:
            cliente.Pluggy("cid", "csecret").transacoes("aaaaaaaa-0000-4000-8000-000000000001", date(2026, 11, 1))
        self.assertEqual(api.chamadas[0][2]["timeout"], 20)
        self.assertEqual(api.chamadas[0][2]["json"], {"clientId": "cid", "clientSecret": "csecret"})
        gets = [c for c in api.chamadas if c[0] == "GET"]
        self.assertEqual(len(gets), 2)  # seguiu o cursor
        self.assertTrue(all(c[2]["timeout"] == 20 and c[2]["headers"]["X-API-KEY"] == "chave-secreta" for c in gets))
        self.assertIn("after=cursor2", gets[1][1])

    def test_falha_de_rede_e_http_viram_pluggyerro_sem_vazar_segredo(self):
        with mock.patch("pluggy.cliente.requests.post", side_effect=requests.ConnectTimeout("csecret")):
            with self.assertRaises(cliente.PluggyErro) as e:
                cliente.Pluggy("cid", "csecret").contas("x")
        self.assertNotIn("csecret", str(e.exception))
        with Api() as api, mock.patch("pluggy.cliente.requests.request", return_value=Resp({}, 500)):
            with self.assertRaises(cliente.PluggyErro):
                cliente.Pluggy("cid", "csecret").item("x")

    def test_so_401_e_403_dizem_chaves_recusadas(self):
        for status, texto in ((401, "recusou as chaves"), (403, "recusou as chaves"), (500, "tente de novo"), (429, "tente de novo")):
            with mock.patch("pluggy.cliente.requests.post", return_value=Resp({}, status)):
                with self.assertRaises(cliente.PluggyErro) as e:
                    cliente.Pluggy("cid", "csecret").item("x")
            self.assertIn(texto.lower(), str(e.exception).lower(), status)
        self.assertNotIn("chaves", str(e.exception))

    def test_sem_chaves_da_erro_claro(self):
        with self.assertRaisesMessage(cliente.PluggyErro, "não estão configuradas"):
            cliente.Pluggy("", "").item("x")


class Agendador(Base):
    def test_sincroniza_no_maximo_a_cada_6h_e_erro_nao_derruba(self):
        agora = timezone.now()
        with Api():
            rodar_uma_vez(agora)
            self.assertEqual(Lancamento.objects.count(), 3)
            Lancamento.objects.all().delete()
            rodar_uma_vez(agora + timedelta(hours=5))
            self.assertEqual(Lancamento.objects.count(), 0)
            rodar_uma_vez(agora + timedelta(hours=7))
            self.assertEqual(Lancamento.objects.count(), 3)

    def test_excecao_do_sync_nao_derruba_o_agendador(self):
        with mock.patch("core.agendador.sincronizar_vencidas", side_effect=RuntimeError("boom")), \
                self.assertLogs("core.agendador", "ERROR"):
            rodar_uma_vez(timezone.now())

    def test_erro_http_da_pluggy_nao_quebra_e_nao_insiste(self):
        agora = timezone.now()
        with mock.patch("pluggy.cliente.requests.post", return_value=Resp({}, 401)) as p:
            rodar_uma_vez(agora)
            rodar_uma_vez(agora + timedelta(minutes=1))
        self.assertEqual(p.call_count, 1)
        self.cx.refresh_from_db()
        self.assertEqual(self.cx.status, "erro")


class ConexaoPessoal(Base):
    def test_visibilidade_sempre_pessoal(self):
        c = ConexaoPluggy.objects.create(dono=self.a, item_id="x", visibilidade="casal")
        self.assertEqual(c.visibilidade, "pessoal")
        c.visibilidade = "casa"
        c.save()
        c.refresh_from_db()
        self.assertEqual(c.visibilidade, "pessoal")


class Privacidade(PrivacidadeMixin, TestCase):
    url_lista = "/financas/conexoes/"

    def criar(self, dono, visibilidade):
        return ConexaoPluggy.objects.create(dono=dono, visibilidade=visibilidade, item_id=f"segredo-{dono.pk}-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("post", f"/financas/conexoes/{obj.pk}/atualizar/"), ("post", f"/financas/conexoes/{obj.pk}/remover/")]

    def texto(self, obj):
        return obj.item_id

    def url_apagar(self, obj):
        return f"/financas/conexoes/{obj.pk}/remover/"

    def test_os_dois_veem_casal_e_casa(self):
        # conexão nunca é compartilhada: mesmo criada como casal/casa, B não vê
        for vis in ("casal", "casa"):
            obj = self.criar(self.a, vis)
            self.client.force_login(self.b)
            self.assertNotContains(self.client.get(self.url_lista), self.texto(obj))
            obj.delete()

    def test_so_o_dono_apaga(self):
        obj = self.criar(self.a, "casal")
        self.client.force_login(self.b)
        self.assertEqual(self.client.post(self.url_apagar(obj)).status_code, 404)
        self.assertTrue(ConexaoPluggy.objects.filter(pk=obj.pk).exists())


@override_settings(PLUGGY_CLIENT_ID="cid", PLUGGY_CLIENT_SECRET="csecret")
class Tela(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12)
        self.client.force_login(self.a)

    def test_adicionar_sincroniza_e_lista(self):
        with Api():
            r = self.client.post("/financas/conexoes/", {"item_id": ITEM}, follow=True)
        self.assertContains(r, "3 lançamento(s) novo(s)")
        self.assertContains(r, ITEM)
        self.assertEqual(Lancamento.objects.count(), 3)
        self.assertContains(r, "30/11/2027")

    def test_item_invalido_ou_repetido_recusado(self):
        self.assertContains(self.client.post("/financas/conexoes/", {"item_id": "lixo"}), "Cole o id")
        ConexaoPluggy.objects.create(dono=self.a, item_id=ITEM)
        self.assertContains(self.client.post("/financas/conexoes/", {"item_id": ITEM}), "Não foi possível adicionar esta conexão")

    def test_reconectar_aparece_com_erro_ou_vencimento_proximo(self):
        cx = ConexaoPluggy.objects.create(dono=self.a, item_id=ITEM, status="ok",
                                          consentimento_expira_em=timezone.now() + timedelta(days=200))
        self.assertNotContains(self.client.get("/financas/conexoes/"), "Reconectar")
        cx.consentimento_expira_em = timezone.now() + timedelta(days=10)
        cx.save()
        self.assertContains(self.client.get("/financas/conexoes/"), "Reconectar")
        cx.consentimento_expira_em, cx.status = None, "erro"
        cx.save()
        self.assertContains(self.client.get("/financas/conexoes/"), "Reconectar")

    def test_atualizar_e_remover_preservam_o_importado(self):
        cx = ConexaoPluggy.objects.create(dono=self.a, item_id=ITEM)
        with Api():
            r = self.client.post(f"/financas/conexoes/{cx.pk}/atualizar/", follow=True)
        self.assertContains(r, "3 lançamento(s) novo(s)")
        self.client.post(f"/financas/conexoes/{cx.pk}/remover/")
        self.assertFalse(ConexaoPluggy.objects.exists())
        self.assertEqual((Conta.objects.count(), Lancamento.objects.count()), (1, 3))

    def test_get_nao_atualiza_nem_remove(self):
        cx = ConexaoPluggy.objects.create(dono=self.a, item_id=ITEM)
        self.assertEqual(self.client.get(f"/financas/conexoes/{cx.pk}/remover/").status_code, 405)

    def test_aviso_de_cartao_sem_dias_e_link_na_tela_de_financas(self):
        Conta.objects.create(dono=self.a, nome="Cartão X", tipo="cartao", pluggy_id="p1")
        self.assertContains(self.client.get("/financas/conexoes/"), "Preencha o dia de fechamento")
        self.assertContains(self.client.get("/financas/"), "/financas/conexoes/")


class Restricoes(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12)
        self.c1 = Conta.objects.create(dono=self.a, nome="1")
        self.c2 = Conta.objects.create(dono=self.a, nome="2")

    def cria(self, **kw):
        d = dict(conta=self.c1, tipo="saida", valor=1, criado_por=self.a)
        d.update(kw)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Lancamento.objects.create(**d)

    def test_valor_positivo(self):
        self.cria(valor=0)
        self.cria(valor=-1)

    def test_destino_so_em_transferencia_e_diferente_da_origem(self):
        self.cria(conta_destino=self.c2)
        self.cria(tipo="transferencia", conta_destino=self.c1)
        Lancamento.objects.create(conta=self.c1, tipo="transferencia", valor=1, conta_destino=self.c2, criado_por=self.a)


class SaldoImportadoNaoEditavel(TestCase):
    def test_saldo_inicial_de_conta_importada_nao_muda_pelo_form(self):
        a = User.objects.create_user("a", password="x" * 12)
        self.client.force_login(a)
        c = Conta.objects.create(dono=a, nome="Banco", pluggy_id="p1", saldo_inicial=Decimal("10.00"))
        r = self.client.get(f"/financas/contas/{c.pk}/")
        self.assertContains(r, "O saldo segue o banco.")
        self.client.post(f"/financas/contas/{c.pk}/", {"nome": "Novo", "tipo": "corrente", "saldo_inicial": "999"})
        c.refresh_from_db()
        self.assertEqual((c.nome, c.saldo_inicial), ("Novo", Decimal("10.00")))
        m = Conta.objects.create(dono=a, nome="Manual")
        self.client.post(f"/financas/contas/{m.pk}/", {"nome": "Manual", "tipo": "corrente", "saldo_inicial": "5"})
        m.refresh_from_db()
        self.assertEqual(m.saldo_inicial, Decimal("5"))
