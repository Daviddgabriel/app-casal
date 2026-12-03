from datetime import date
from decimal import Decimal

from django.utils import timezone

from financas.calculo import dividir, metade, resumo_mes
from financas.models import Categoria
from financas.tests.test_divisao import Base
from financas.tests.test_saldo import conta, lanc

D = Decimal


def d(a, m, dia):
    return date(a, m, dia)


class Metade(Base):
    def test_metade_para_baixo(self):
        self.assertEqual(metade(D("87.41")), D("43.70"))
        self.assertEqual(metade(D("0.01")), D("0.00"))
        self.assertEqual(metade(D("100")), D("50.00"))


class Resumo(Base):
    def test_minhas_conta_so_a_minha_parte(self):
        lanc(self.nu_a, "entrada", "6400", data=d(2026, 12, 1))
        dividir(lanc(self.nu_a, "saida", "486.40", data=d(2026, 12, 2)))
        dividir(lanc(self.nu_b, "saida", "31.60", data=d(2026, 12, 3)))
        r = resumo_mes(self.a, "minhas", 2026, 12)
        self.assertEqual((r.entradas, r.saidas), (D("6400.00"), D("259.00")))  # 243.20 + 15.80

    def test_casa_separado_de_casal(self):
        dividir(lanc(self.nu_a, "saida", "100", data=d(2026, 12, 2)), area="casa")
        self.assertEqual(resumo_mes(self.b, "casa", 2026, 12).saidas, D("100.00"))
        self.assertEqual(resumo_mes(self.b, "casal", 2026, 12).saidas, D("0"))

    def test_mes_vizinho_nao_entra(self):
        lanc(self.nu_a, "saida", "10", data=d(2026, 11, 30))
        lanc(self.nu_a, "saida", "20", data=d(2027, 1, 1))
        lanc(self.nu_a, "saida", "5", data=d(2026, 12, 1))
        lanc(self.nu_a, "saida", "7", data=d(2026, 12, 31))
        self.assertEqual(resumo_mes(self.a, "minhas", 2026, 12).saidas, D("12.00"))

    def test_dezembro_e_janeiro(self):
        lanc(self.nu_a, "saida", "3", data=d(2027, 1, 15))
        self.assertEqual(resumo_mes(self.a, "minhas", 2027, 1).saidas, D("3.00"))

    def test_transferencia_nunca_e_entrada_nem_saida(self):
        cart = conta(self.a, visibilidade="pessoal", tipo="carteira")
        lanc(self.nu_a, "transferencia", "50", conta_destino=cart, data=d(2026, 12, 2))
        r = resumo_mes(self.a, "minhas", 2026, 12)
        self.assertEqual((r.entradas, r.saidas), (D("0"), D("0")))

    def test_transferencia_da_pessoal_de_a_para_casal_nao_aparece(self):
        casal = conta(self.a, nome="CasalConta", visibilidade="casal")
        lanc(self.nu_a, "transferencia", "50", conta_destino=casal, data=d(2026, 12, 2))
        for u in (self.a, self.b):
            for aba in ("minhas", "casal", "casa"):
                r = resumo_mes(u, aba, 2026, 12)
                self.assertEqual((r.entradas, r.saidas), (D("0"), D("0")), (u, aba))
        self.client.force_login(self.b)
        for aba in ("minhas", "casal", "casa"):
            self.assertNotContains(self.client.get(f"/financas/?aba={aba}&ano=2026&mes=12"), "NubankDeA")

    def test_divida_em_conta_casal_conta_uma_vez(self):
        c = conta(self.a, visibilidade="casal")
        dividir(lanc(c, "saida", "100", data=d(2026, 12, 2)))
        self.assertEqual(resumo_mes(self.a, "casal", 2026, 12).saidas, D("100.00"))
        self.assertEqual(resumo_mes(self.a, "minhas", 2026, 12).saidas, D("0"))

    def test_dividida_em_conta_casal_com_area_casa_so_conta_no_casal(self):
        c = conta(self.a, visibilidade="casal")
        dividir(lanc(c, "saida", "100", data=d(2026, 12, 2)), area="casa")
        self.assertEqual(resumo_mes(self.a, "casal", 2026, 12).saidas, D("100.00"))
        self.assertEqual(resumo_mes(self.a, "casa", 2026, 12).saidas, D("0"))

    def test_por_categoria_minhas_so_a_minha_parte(self):
        mer, laz = Categoria.objects.get_or_create(nome="Mercado")[0], Categoria.objects.get_or_create(nome="Lazer")[0]
        dividir(lanc(self.nu_a, "saida", "100", categoria=mer, data=d(2026, 12, 2)))   # 50
        dividir(lanc(self.nu_b, "saida", "30", categoria=mer, data=d(2026, 12, 3)))    # 15
        lanc(self.nu_a, "saida", "80", categoria=laz, data=d(2026, 12, 4))
        lanc(self.nu_a, "saida", "5", data=d(2026, 12, 5))
        lanc(self.nu_b, "saida", "999", categoria=laz, data=d(2026, 12, 5))            # não dividida do outro
        r = resumo_mes(self.a, "minhas", 2026, 12)
        self.assertEqual(r.por_categoria, [("Lazer", D("80.00")), ("Mercado", D("65.00")), ("Sem categoria", D("5.00"))])
        self.assertEqual(r.saidas, D("150.00"))

    def test_por_categoria_casal(self):
        mer = Categoria.objects.get_or_create(nome="Mercado")[0]
        dividir(lanc(self.nu_a, "saida", "100", categoria=mer, data=d(2026, 12, 2)))
        self.assertEqual(resumo_mes(self.b, "casal", 2026, 12).por_categoria, [("Mercado", D("100.00"))])

    def test_saldo_e_contas_da_aba(self):
        conta(self.a, nome="Cartao", visibilidade="pessoal", tipo="cartao", dia_fechamento=28, dia_vencimento=6)
        conta(self.a, nome="Casal1", visibilidade="casal", saldo_inicial="500")
        lanc(self.nu_a, "entrada", "100", data=d(2026, 11, 1))
        r = resumo_mes(self.a, "minhas", 2026, 12)
        self.assertEqual(r.saldo_contas, D("100.00"))
        self.assertEqual(sorted(c.nome for c, _ in r.contas), ["Cartao", "NubankDeA"])
        self.assertEqual(resumo_mes(self.b, "casal", 2026, 12).saldo_contas, D("500.00"))
        self.assertEqual(resumo_mes(self.b, "minhas", 2026, 12).contas, [(self.nu_b, D("0"))])


class Tela(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.a)

    def test_params_invalidos_nao_quebram(self):
        for q in ("?aba=xx", "?ano=abc&mes=1", "?ano=2026&mes=13", "?ano=99999&mes=1", "?ano=0&mes=1", "?aba=casa&ano=2026"):
            self.assertEqual(self.client.get("/financas/" + q).status_code, 200, q)

    def test_abas_e_navegacao_de_mes(self):
        r = self.client.get("/financas/?aba=casal&ano=2026&mes=12")
        self.assertContains(r, "Dezembro 2026")
        self.assertContains(r, "?aba=casal&amp;ano=2026&amp;mes=11")
        self.assertContains(r, "?aba=casal&amp;ano=2027&amp;mes=1")

    def test_cartao_mostra_fatura_e_link(self):
        c = conta(self.a, nome="CartaoA", visibilidade="pessoal", tipo="cartao", dia_fechamento=28, dia_vencimento=6)
        lanc(c, "saida", "123.45", data=timezone.localdate())
        r = self.client.get("/financas/")
        self.assertContains(r, f"/financas/contas/{c.pk}/fatura/")
        self.assertContains(r, "R$ 123,45")

    def test_cartao_com_fatura_do_mes_seguinte_nao_quebra(self):
        conta(self.a, nome="CartaoA", visibilidade="pessoal", tipo="cartao", dia_fechamento=1, dia_vencimento=10)
        self.assertEqual(self.client.get("/financas/?ano=2026&mes=12").status_code, 200)

    def test_cartao_do_outro_nao_aparece(self):
        c = conta(self.b, nome="CartaoDeB", visibilidade="pessoal", tipo="cartao", dia_fechamento=28, dia_vencimento=6)
        for aba in ("minhas", "casal", "casa"):
            self.assertNotContains(self.client.get(f"/financas/?aba={aba}"), "CartaoDeB")

    def test_resumo_na_tela(self):
        lanc(self.nu_a, "entrada", "6400", data=d(2026, 12, 1))
        dividir(lanc(self.nu_a, "saida", "100", descricao="Pao", data=d(2026, 12, 2)))
        r = self.client.get("/financas/?ano=2026&mes=12")
        self.assertContains(r, "R$ 6.400,00")
        self.assertContains(r, "R$ 50,00")
        self.assertContains(r, "Para onde foi")
        self.assertContains(r, "Sem categoria")
        self.assertContains(r, "Pao")
        self.assertNotContains(self.client.get("/financas/?aba=casa&ano=2026&mes=12"), "Divididas com o casal")
