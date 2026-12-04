from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import TestCase
from django.utils import timezone

from contas_pagar import regras
from contas_pagar.models import ContaPagar
from core.testes_privacidade import PrivacidadeMixin
from financas.models import Conta, Lancamento


def criar(dono, vis="casa", descricao="Internet", valor="100.00", vencimento=None, **kw):
    return ContaPagar.objects.create(
        dono=dono, visibilidade=vis, descricao=descricao, valor=Decimal(valor),
        vencimento=vencimento or timezone.localdate(), **kw)


class ContaPagarPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/contas/"

    def criar(self, dono, visibilidade):
        return criar(dono, visibilidade, descricao=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("get", f"/contas/{obj.pk}/editar/"), ("post", f"/contas/{obj.pk}/editar/"),
                ("post", f"/contas/{obj.pk}/apagar/"), ("post", f"/contas/{obj.pk}/paguei/")]

    def texto(self, obj):
        return obj.descricao

    def url_apagar(self, obj):
        return f"/contas/{obj.pk}/apagar/"


class DoisUsuarios(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12)
        self.b = User.objects.create_user("b", password="x" * 12)


class Regras(DoisUsuarios):
    def setUp(self):
        super().setUp()
        self.nu_a = Conta.objects.create(dono=self.a, visibilidade="pessoal", nome="Nu A")
        self.casa = Conta.objects.create(dono=self.a, visibilidade="casa", nome="Casa")

    def test_paguei_recorrente_cria_proxima(self):
        cp = criar(self.a, "casa", vencimento=date(2027, 1, 31), recorrente_mensal=True)
        nova = regras.pagar(cp, self.b, None, date(2027, 1, 30))
        self.assertEqual(nova.vencimento, date(2027, 2, 28))
        self.assertEqual((nova.dono, nova.visibilidade, nova.valor, nova.descricao), (self.a, "casa", cp.valor, cp.descricao))
        self.assertIsNone(nova.pago_em)
        cp.refresh_from_db()
        self.assertEqual(cp.pago_em, date(2027, 1, 30))

    def test_paguei_dezembro_vira_janeiro(self):
        cp = criar(self.a, vencimento=date(2026, 12, 15), recorrente_mensal=True)
        self.assertEqual(regras.pagar(cp, self.a, None, date(2026, 12, 3)).vencimento, date(2027, 1, 15))

    def test_paguei_nao_recorrente_nao_cria_proxima(self):
        cp = criar(self.a)
        self.assertIsNone(regras.pagar(cp, self.a, None, date(2026, 12, 3)))
        self.assertEqual(ContaPagar.objects.count(), 1)

    def test_paguei_com_conta_pessoal_do_outro_da_404(self):
        cp = criar(self.a, "casa")
        with self.assertRaises(Http404):
            regras.pagar(cp, self.b, self.nu_a, date(2026, 12, 3))
        cp.refresh_from_db()
        self.assertIsNone(cp.pago_em)
        self.assertEqual(Lancamento.objects.count(), 0)

    def test_paguei_com_conta_cria_saida_e_vincula(self):
        cp = criar(self.a, "casa", valor="119.90")
        regras.pagar(cp, self.b, self.casa, date(2026, 12, 3))
        cp.refresh_from_db()
        l = cp.lancamento
        self.assertEqual((l.tipo, l.conta, l.valor, l.data, l.descricao, l.categoria, l.criado_por),
                         ("saida", self.casa, Decimal("119.90"), date(2026, 12, 3), "Internet", None, self.b))

    def test_pagar_duas_vezes_e_no_op(self):
        cp = criar(self.a, "casa", recorrente_mensal=True)
        self.assertIsNotNone(regras.pagar(cp, self.a, self.casa, date(2026, 12, 3)))
        self.assertIsNone(regras.pagar(cp, self.a, self.casa, date(2026, 12, 4)))
        self.assertEqual(Lancamento.objects.count(), 1)
        self.assertEqual(ContaPagar.objects.count(), 2)

    def test_vencendo_inclui_vencidas_e_ate_3_dias(self):
        hoje = date(2026, 12, 10)
        venc = criar(self.a, "casa", "vencida", vencimento=hoje - timedelta(days=5))
        d3 = criar(self.a, "casa", "d3", vencimento=hoje + timedelta(days=3))
        criar(self.a, "casa", "d4", vencimento=hoje + timedelta(days=4))
        criar(self.a, "casa", "paga", vencimento=hoje, pago_em=hoje)
        criar(self.a, "pessoal", "do outro", vencimento=hoje)
        self.assertEqual(set(regras.vencendo(self.b, hoje)), {venc, d3})
        self.assertEqual(regras.vencendo(self.a, hoje).count(), 3)


class Views(DoisUsuarios):
    def test_paguei_get_405(self):
        cp = criar(self.a, "casa")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(f"/contas/{cp.pk}/paguei/").status_code, 405)

    def test_paguei_invalido_avisa_e_nao_marca(self):
        cp = criar(self.a, "casal")
        self.client.force_login(self.a)
        self.assertContains(self.client.post(f"/contas/{cp.pk}/paguei/", {"data": "abc"}, follow=True), "Pagamento não registrado")
        cp.refresh_from_db()
        self.assertIsNone(cp.pago_em)

    def test_paguei_post_marca_e_lanca(self):
        c = Conta.objects.create(dono=self.b, visibilidade="casa", nome="C")
        cp = criar(self.a, "casal")
        self.client.force_login(self.b)
        r = self.client.post(f"/contas/{cp.pk}/paguei/", {"conta": c.pk, "data": "2026-12-03"})
        self.assertEqual(r.status_code, 302)
        cp.refresh_from_db()
        self.assertEqual(cp.pago_em, date(2026, 12, 3))
        self.assertEqual(Lancamento.objects.get().conta, c)

    def test_paguei_sem_conta_so_marca(self):
        cp = criar(self.a, "casa")
        self.client.force_login(self.b)
        self.client.post(f"/contas/{cp.pk}/paguei/", {"conta": "", "data": ""})
        cp.refresh_from_db()
        self.assertEqual(cp.pago_em, timezone.localdate())
        self.assertEqual(Lancamento.objects.count(), 0)

    def test_paguei_conta_pessoal_do_outro_404(self):
        c = Conta.objects.create(dono=self.a, visibilidade="pessoal", nome="C")
        cp = criar(self.a, "casa")
        self.client.force_login(self.b)
        self.assertEqual(self.client.post(f"/contas/{cp.pk}/paguei/", {"conta": c.pk}).status_code, 404)

    def test_criar(self):
        self.client.force_login(self.a)
        r = self.client.post("/contas/nova/", {"descricao": "Luz", "valor": "150.00", "vencimento": "2026-12-18",
                                              "visibilidade": "casa", "recorrente_mensal": "on"})
        self.assertEqual(r.status_code, 302)
        cp = ContaPagar.objects.get()
        self.assertEqual((cp.dono, cp.visibilidade, cp.recorrente_mensal), (self.a, "casa", True))

    def test_valor_deve_ser_positivo(self):
        self.client.force_login(self.a)
        r = self.client.post("/contas/nova/", {"descricao": "Luz", "valor": "0", "vencimento": "2026-12-18"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ContaPagar.objects.count(), 0)

    def test_nao_dono_edita_conteudo_mas_nao_visibilidade(self):
        cp = criar(self.a, "casa")
        self.client.force_login(self.b)
        self.client.post(f"/contas/{cp.pk}/editar/", {"descricao": "Nova", "valor": "10", "vencimento": "2026-12-20",
                                                     "visibilidade": "pessoal"})
        cp.refresh_from_db()
        self.assertEqual((cp.descricao, cp.visibilidade, cp.dono), ("Nova", "casa", self.a))

    def test_editar_vencimento_zera_aviso(self):
        cp = criar(self.a, "casa", vencimento=date(2026, 12, 10), aviso_enviado_em=timezone.now())
        self.client.force_login(self.a)
        d = {"descricao": cp.descricao, "valor": "100.00", "vencimento": "2026-12-10", "visibilidade": "casa"}
        self.client.post(f"/contas/{cp.pk}/editar/", d)
        cp.refresh_from_db()
        self.assertIsNotNone(cp.aviso_enviado_em)  # vencimento igual: mantém
        self.client.post(f"/contas/{cp.pk}/editar/", {**d, "vencimento": "2026-12-20"})
        cp.refresh_from_db()
        self.assertIsNone(cp.aviso_enviado_em)

    def test_cabecalho_totais_e_listas(self):
        hoje = timezone.localdate()
        ini = hoje.replace(day=1)
        criar(self.a, "casa", "atrasada-mes-passado", valor="10.00", vencimento=ini - timedelta(days=3))
        criar(self.a, "casa", "do-mes", valor="20.00", vencimento=ini + timedelta(days=27))
        criar(self.a, "casa", "paga-mes", valor="5.00", vencimento=ini, pago_em=ini)
        criar(self.a, "casa", "paga-antiga", valor="999.00", vencimento=ini - timedelta(days=40),
              pago_em=ini - timedelta(days=40))
        criar(self.a, "pessoal", "secreta", valor="777.00", vencimento=ini)
        self.client.force_login(self.b)
        r = self.client.get("/contas/")
        self.assertEqual(r.context["falta"], Decimal("30.00"))
        self.assertEqual(r.context["pago"], Decimal("5.00"))
        self.assertContains(r, "venceu")
        self.assertContains(r, "paga-mes")
        self.assertNotContains(r, "paga-antiga")
        self.assertNotContains(r, "secreta")

    def test_aba_minhas_so_pessoal_do_proprio(self):
        criar(self.a, "casa", "x-casa")
        criar(self.a, "pessoal", "x-pessoal")
        self.client.force_login(self.a)
        r = self.client.get("/contas/?aba=minhas")
        self.assertContains(r, "x-pessoal")
        self.assertNotContains(r, "x-casa")
