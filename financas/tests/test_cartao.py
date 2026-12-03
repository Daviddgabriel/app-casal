from datetime import date
from decimal import Decimal
from unittest import skip

from django.test import TestCase

from financas.calculo import fatura_atual, periodo_fatura, total_fatura, vencimento_fatura
from financas.tests.test_privacidade import DoisUsuarios
from financas.tests.test_saldo import conta, lanc


class Periodo(DoisUsuarios):
    def cartao(self, fech, venc, **kw):
        return conta(self.a, tipo="cartao", dia_fechamento=fech, dia_vencimento=venc, **kw)

    def test_periodo_fatura(self):
        self.assertEqual(periodo_fatura(self.cartao(28, 6), 2026, 12), (date(2026, 11, 29), date(2026, 12, 28)))

    def test_fechamento_dia_31_em_fevereiro(self):
        self.assertEqual(periodo_fatura(self.cartao(31, 10), 2027, 2), (date(2027, 2, 1), date(2027, 2, 28)))

    def test_fechamento_dia_31_em_marco(self):
        self.assertEqual(periodo_fatura(self.cartao(31, 10), 2027, 3), (date(2027, 3, 1), date(2027, 3, 31)))

    def test_janeiro_usa_dezembro_do_ano_anterior(self):
        self.assertEqual(periodo_fatura(self.cartao(28, 6), 2027, 1), (date(2026, 12, 29), date(2027, 1, 28)))

    def test_mes_anterior_com_fechamento_limitado(self):
        # fecha 30: fev/2027 fecha dia 28, março começa em 1/3
        self.assertEqual(periodo_fatura(self.cartao(30, 10), 2027, 3), (date(2027, 3, 1), date(2027, 3, 30)))

    def test_vencimento(self):
        self.assertEqual(vencimento_fatura(self.cartao(28, 6), 2026, 12), date(2027, 1, 6))
        self.assertEqual(vencimento_fatura(self.cartao(5, 12), 2026, 12), date(2026, 12, 12))
        self.assertEqual(vencimento_fatura(self.cartao(28, 28), 2026, 12), date(2027, 1, 28))
        self.assertEqual(vencimento_fatura(self.cartao(10, 31), 2027, 1), date(2027, 1, 31))
        self.assertEqual(vencimento_fatura(self.cartao(31, 31), 2027, 1), date(2027, 2, 28))

    def test_fatura_atual(self):
        c = self.cartao(28, 6)
        self.assertEqual(fatura_atual(c, date(2026, 12, 28)), (2026, 12))
        self.assertEqual(fatura_atual(c, date(2026, 12, 29)), (2027, 1))
        self.assertEqual(fatura_atual(c, date(2026, 12, 3)), (2026, 12))

    def test_total_fatura(self):
        nu = conta(self.a, saldo_inicial="2000")
        c = self.cartao(28, 6)
        lanc(c, "saida", "100", data=date(2026, 11, 29))
        lanc(c, "saida", "50", data=date(2026, 12, 28))
        lanc(c, "saida", "999", data=date(2026, 11, 28))   # fatura anterior
        lanc(c, "saida", "999", data=date(2026, 12, 29))   # próxima
        lanc(c, "entrada", "30", data=date(2026, 12, 5))   # estorno
        lanc(nu, "transferencia", "70", conta_destino=c, data=date(2026, 12, 6))  # pagamento
        self.assertEqual(total_fatura(c, 2026, 12), Decimal("120.00"))

    @skip("resumo_mes chega na Task 10")
    def test_pagamento_da_fatura_nao_e_gasto(self):
        from financas.calculo import resumo_mes
        nu = conta(self.a, saldo_inicial="2000")
        c = self.cartao(28, 6)
        lanc(c, "saida", "300", data=date(2026, 12, 2))
        lanc(nu, "transferencia", "300", conta_destino=c, data=date(2026, 12, 6))
        self.assertEqual(resumo_mes(self.a, "minhas", 2026, 12).saidas, Decimal("300.00"))


class FaturaView(DoisUsuarios):
    def setUp(self):
        super().setUp()
        self.c = conta(self.a, tipo="cartao", dia_fechamento=28, dia_vencimento=6, visibilidade="pessoal", nome="Nubank cartao")
        lanc(self.c, "saida", "486.40", data=date(2026, 12, 2), descricao="Supermercado")
        lanc(self.c, "saida", "10", data=date(2026, 11, 20), descricao="Fatura anterior")

    def test_fatura_do_mes(self):
        self.client.force_login(self.a)
        r = self.client.get(f"/financas/contas/{self.c.pk}/fatura/?ano=2026&mes=12")
        self.assertContains(r, "Supermercado")
        self.assertNotContains(r, "Fatura anterior")
        self.assertContains(r, "486,40")
        self.assertContains(r, "fecha 28/12")
        self.assertContains(r, "vence 06/01")
        self.assertContains(r, "transferencia")
        self.assertContains(r, f"conta_destino={self.c.pk}")
        self.assertContains(r, "valor=486.40")

    def test_so_cartao(self):
        self.client.force_login(self.a)
        n = conta(self.a, tipo="corrente")
        self.assertEqual(self.client.get(f"/financas/contas/{n.pk}/fatura/").status_code, 404)

    def test_cartao_pessoal_do_outro_da_404(self):
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(f"/financas/contas/{self.c.pk}/fatura/").status_code, 404)

    def test_default_e_mes_invalido(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(f"/financas/contas/{self.c.pk}/fatura/").status_code, 200)
        self.assertEqual(self.client.get(f"/financas/contas/{self.c.pk}/fatura/?ano=x&mes=13").status_code, 200)

    def test_anos_extremos_nao_quebram(self):
        self.client.force_login(self.a)
        for q in ("ano=1&mes=1", "ano=9998&mes=12"):
            self.assertEqual(self.client.get(f"/financas/contas/{self.c.pk}/fatura/?{q}").status_code, 200, q)

    def test_pagar_preenche_o_form(self):
        nu = conta(self.a, tipo="corrente", nome="Corrente")
        self.client.force_login(self.a)
        r = self.client.get(f"/financas/lancar/?tipo=transferencia&conta_destino={self.c.pk}&valor=486.40")
        self.assertContains(r, 'value="486.40"')
        self.assertContains(r, f'<option value="{self.c.pk}" selected>')
        self.assertContains(r, 'value="transferencia" id="id_tipo_2" required checked')

    def test_link_ver_fatura_na_conta(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.get(f"/financas/contas/{self.c.pk}/"), f"/financas/contas/{self.c.pk}/fatura/")
