from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from contas_pagar.models import ContaPagar
from financas.calculo import dividir, resumo_mes, saldo_acerto
from financas.models import Conta, Lancamento
from financas.tests.test_saldo import conta, lanc
from lembretes.models import Lembrete
from lembretes.regras import marcar_feito
from notas.models import Nota


class Base(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = U.objects.create_user("b", password="x" * 12, first_name="B")
        self.client.force_login(self.a)


class LembreteAtrasado(Base):
    def test_repeticao_atrasada_vai_para_o_futuro(self):
        l = Lembrete.objects.create(dono=self.a, visibilidade="pessoal", titulo="x", repeticao="diaria",
                                    quando=timezone.now() - timedelta(days=5), notificado_em=timezone.now())
        marcar_feito(l, self.a)
        l.refresh_from_db()
        self.assertGreater(l.quando, timezone.now())
        self.assertIsNone(l.notificado_em)
        self.assertNotContains(self.client.get("/lembretes/"), "Atrasados")


class DividirSoPessoal(Base):
    def post(self, c):
        return self.client.post("/financas/lancar/", {"tipo": "saida", "valor": "100", "conta": c.pk,
                                                      "data": "2026-12-03", "dividir": "on", "modo": "metade", "area": "casal"})

    def test_form_recusa_dividir_em_conta_compartilhada(self):
        r = self.post(conta(self.a, visibilidade="casal"))
        self.assertContains(r, "de conta pessoal")
        self.assertFalse(Lancamento.objects.exists())

    def test_form_aceita_em_conta_pessoal(self):
        self.post(conta(self.a, visibilidade="pessoal"))
        self.assertEqual(Lancamento.objects.count(), 1)

    def test_saldo_e_lista_ignoram_divisao_de_conta_compartilhada(self):
        c = conta(self.a, visibilidade="casal")
        dividir(lanc(c, "saida", "100", data=timezone.localdate()))
        self.assertEqual(saldo_acerto(self.a), Decimal("0"))
        self.assertContains(self.client.get("/financas/"), "Nenhum gasto dividido neste mês")


class CartaoForaDoSaldo(Base):
    def test_saldo_contas_exclui_cartao(self):
        conta(self.a, visibilidade="pessoal", saldo_inicial="100")
        conta(self.a, visibilidade="pessoal", tipo="cartao", saldo_inicial="-500", dia_fechamento=5, dia_vencimento=10)
        r = resumo_mes(self.a, "minhas", 2026, 12)
        self.assertEqual(r.saldo_contas, Decimal("100"))
        self.assertEqual(len(r.contas), 2)


class FaturaSemDias(Base):
    def test_sem_dias_redireciona_com_mensagem(self):
        c = conta(self.a, visibilidade="pessoal", tipo="cartao")
        r = self.client.get(f"/financas/contas/{c.pk}/fatura/", follow=True)
        self.assertRedirects(r, f"/financas/contas/{c.pk}/")
        self.assertContains(r, "Preencha o dia de fechamento e de vencimento do cartão.")
        self.assertNotContains(r, f"/financas/contas/{c.pk}/fatura/")


class PushSub(TestCase):
    def sub(self, valor):
        from lembretes import push
        u = get_user_model().objects.create_user(f"p{valor}", password="x" * 12)
        from core.models import InscricaoPush
        InscricaoPush.objects.create(usuario=u, endpoint=f"https://e/{valor}", p256dh="p", auth="a")
        with self.settings(VAPID_PRIVATE_KEY="k", VAPID_PUBLIC_KEY="k", VAPID_EMAIL=valor), \
                mock.patch("pywebpush.webpush") as w:
            push.enviar(u, "oi")
        return w.call_args.kwargs["vapid_claims"]["sub"]

    def test_mailto_nao_duplica(self):
        self.assertEqual(self.sub("mailto:a@b.c"), "mailto:a@b.c")
        self.assertEqual(self.sub("a@b.c"), "mailto:a@b.c")


class VisibilidadeVazia(Base):
    def test_post_vazio_mantem_a_visibilidade(self):
        n = Nota.objects.create(dono=self.a, texto="x", visibilidade="casal")
        self.client.post(f"/notas/{n.pk}/editar/", {"texto": "y", "visibilidade": ""})
        l = Lembrete.objects.create(dono=self.a, titulo="t", visibilidade="casal", quando=timezone.now())
        self.client.post(f"/lembretes/{l.pk}/editar/", {"titulo": "t", "quando": "2026-12-05T10:00",
                                                        "repeticao": "nenhuma", "visibilidade": ""})
        c = conta(self.a, visibilidade="casal")
        self.client.post(f"/financas/contas/{c.pk}/", {"nome": "n", "tipo": "corrente", "saldo_inicial": "0", "visibilidade": ""})
        p = ContaPagar.objects.create(dono=self.a, descricao="d", valor=1, vencimento="2026-12-10", visibilidade="casal")
        self.client.post(f"/contas-pagar/{p.pk}/editar/", {"descricao": "d", "valor": "1", "vencimento": "2026-12-10", "visibilidade": ""})
        for o in (n, l, c, p):
            o.refresh_from_db()
            self.assertEqual(o.visibilidade, "casal", type(o).__name__)


class ContaImportada(Base):
    def test_pluggy_fica_pessoal_e_sem_campo(self):
        c = conta(self.a, visibilidade="pessoal", pluggy_id="pl1")
        self.assertNotContains(self.client.get(f"/financas/contas/{c.pk}/"), 'name="visibilidade"')
        self.client.post(f"/financas/contas/{c.pk}/", {"nome": "n", "tipo": "corrente", "visibilidade": "casal"})
        c.refresh_from_db()
        self.assertEqual(c.visibilidade, "pessoal")
