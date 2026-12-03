from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from financas.calculo import dividir, saldo_acerto
from financas.models import Acerto, Divisao, Lancamento
from financas.tests.test_saldo import conta, lanc


def hoje():
    return timezone.localdate()


class Base(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user("a", password="x" * 12, first_name="Ana")
        self.b = U.objects.create_user("b", password="x" * 12, first_name="Beto")
        self.nu_a = conta(self.a, nome="NubankDeA", visibilidade="pessoal")
        self.nu_b = conta(self.b, nome="NubankDeB", visibilidade="pessoal")


class Calculo(Base):
    def test_metade_com_centavo_impar(self):
        self.assertEqual(dividir(lanc(self.nu_a, "saida", "87.41")).parte_outro, Decimal("43.70"))

    def test_so_saida_e_parte_valida(self):
        with self.assertRaises(ValueError):
            dividir(lanc(self.nu_a, "entrada", "10"))
        for p in ("0", "-1", "10.01"):
            with self.assertRaises(ValueError):
                dividir(lanc(self.nu_a, "saida", "10"), parte_outro=Decimal(p))
        self.assertEqual(dividir(lanc(self.nu_a, "saida", "10"), Decimal("10")).parte_outro, Decimal("10"))

    def test_saldo_acerto(self):
        dividir(lanc(self.nu_a, "saida", "486.40"))
        dividir(lanc(self.nu_b, "saida", "31.60"))
        self.assertEqual(saldo_acerto(self.a), Decimal("227.40"))
        self.assertEqual(saldo_acerto(self.b), Decimal("-227.40"))
        Acerto.objects.create(de=self.b, para=self.a, valor=Decimal("227.40"), data=hoje(), criado_por=self.b)
        self.assertEqual(saldo_acerto(self.a), Decimal("0"))
        self.assertEqual(saldo_acerto(self.b), Decimal("0"))

    def test_saldo_sem_nada_e_zero(self):
        self.assertEqual(saldo_acerto(self.a), Decimal("0"))


class Visao(Base):
    def test_outro_ve_o_gasto_mas_nao_a_conta(self):
        l = lanc(self.nu_a, "saida", "486.40", descricao="Supermercado")
        dividir(l)
        self.client.force_login(self.b)
        r = self.client.get("/financas/?aba=casal")
        self.assertContains(r, "Supermercado")
        self.assertNotContains(r, self.nu_a.nome)
        self.assertEqual(self.client.get(f"/financas/contas/{self.nu_a.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/financas/lancamentos/{l.id}/editar/").status_code, 404)
        self.assertEqual(self.client.post(f"/financas/lancamentos/{l.id}/apagar/").status_code, 404)

    def test_nao_dividido_continua_invisivel(self):
        lanc(self.nu_a, "saida", "5", descricao="Segredo")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get("/financas/"), "Segredo")

    def test_dono_ve_nome_da_propria_conta(self):
        dividir(lanc(self.nu_a, "saida", "10", descricao="Pao"))
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/financas/"), "NubankDeA")

    def test_bloco_e_linha_de_acerto(self):
        dividir(lanc(self.nu_a, "saida", "100", descricao="Pao"))
        self.client.force_login(self.b)
        r = self.client.get("/financas/")
        self.assertContains(r, "Você deve R$ 50,00 a Ana")
        self.assertContains(r, "Acertar")
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/financas/"), "Beto te deve R$ 50,00")

    def test_tudo_acertado(self):
        self.client.force_login(self.a)
        r = self.client.get("/financas/")
        self.assertContains(r, "Tudo acertado")
        self.assertNotContains(r, "/financas/acertar/")


class AcertarView(Base):
    def test_acertar_cria_acerto_e_zera(self):
        dividir(lanc(self.nu_a, "saida", "100"))
        self.client.force_login(self.b)
        self.assertEqual(self.client.get("/financas/acertar/").status_code, 405)
        self.assertRedirects(self.client.post("/financas/acertar/"), "/financas/")
        ac = Acerto.objects.get()
        self.assertEqual((ac.de, ac.para, ac.valor, ac.criado_por, ac.data), (self.b, self.a, Decimal("50.00"), self.b, hoje()))
        self.assertEqual(saldo_acerto(self.a), Decimal("0"))

    def test_credor_tambem_acerta_com_a_direcao_certa(self):
        dividir(lanc(self.nu_a, "saida", "100"))
        self.client.force_login(self.a)
        self.client.post("/financas/acertar/")
        ac = Acerto.objects.get()
        self.assertEqual((ac.de, ac.para), (self.b, self.a))

    def test_saldo_zero_nao_cria(self):
        self.client.force_login(self.a)
        r = self.client.post("/financas/acertar/", follow=True)
        self.assertFalse(Acerto.objects.exists())
        self.assertContains(r, "Nada a acertar")


class Formulario(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.a)

    def post(self, **kw):
        d = {"tipo": "saida", "valor": "100", "conta": self.nu_a.pk, "data": "2026-12-03", "dividir": "on",
             "modo": "metade", "area": "casal"}
        d.update(kw)
        return self.client.post("/financas/lancar/", d)

    def test_metade(self):
        self.assertRedirects(self.post(), "/financas/")
        d = Divisao.objects.get()
        self.assertEqual((d.parte_outro, d.area), (Decimal("50.00"), "casal"))

    def test_outro_valor_e_casa(self):
        self.post(modo="outro", parte_outro="30", area="casa")
        d = Divisao.objects.get()
        self.assertEqual((d.parte_outro, d.area), (Decimal("30.00"), "casa"))

    def test_outro_valor_invalido(self):
        for p in ("", "0", "100.01"):
            self.assertEqual(self.post(modo="outro", parte_outro=p).status_code, 200)
        self.assertFalse(Lancamento.objects.exists())

    def test_sem_checkbox_nao_divide(self):
        self.post(dividir="")
        self.assertFalse(Divisao.objects.exists())

    def test_entrada_ignora_divisao(self):
        self.post(tipo="entrada")
        self.assertTrue(Lancamento.objects.exists())
        self.assertFalse(Divisao.objects.exists())

    def test_editar_preenchido_desmarcar_apaga_e_mudar_tipo_apaga(self):
        self.post(modo="outro", parte_outro="30")
        l = Lancamento.objects.get()
        r = self.client.get(f"/financas/lancamentos/{l.pk}/editar/")
        self.assertContains(r, "30.00")
        self.client.post(f"/financas/lancamentos/{l.pk}/editar/", {"tipo": "saida", "valor": "100", "conta": self.nu_a.pk, "data": "2026-12-03"})
        self.assertFalse(Divisao.objects.exists())
        self.post()
        l = Lancamento.objects.exclude(pk=l.pk).get()
        self.client.post(f"/financas/lancamentos/{l.pk}/editar/", {"tipo": "entrada", "valor": "100", "conta": self.nu_a.pk, "data": "2026-12-03", "dividir": "on", "modo": "metade"})
        self.assertFalse(Divisao.objects.exists())

    def test_editar_valor_com_metade_recalcula(self):
        self.post()
        l = Lancamento.objects.get()
        self.client.post(f"/financas/lancamentos/{l.pk}/editar/", {"tipo": "saida", "valor": "87.41", "conta": self.nu_a.pk, "data": "2026-12-03", "dividir": "on", "modo": "metade", "area": "casal"})
        self.assertEqual(Divisao.objects.get().parte_outro, Decimal("43.70"))


class MetadeZero(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.a)

    def dados(self, valor):
        return {"tipo": "saida", "valor": valor, "conta": self.nu_a.pk, "data": "2026-12-03",
                "dividir": "on", "modo": "metade", "area": "casal"}

    def test_criar_com_metade_zero_da_erro_e_nao_salva(self):
        r = self.client.post("/financas/lancar/", self.dados("0.01"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "maior que zero")
        self.assertFalse(Lancamento.objects.exists())

    def test_editar_para_metade_zero_nao_muda_nada(self):
        l = lanc(self.nu_a, "saida", "100")
        dividir(l)
        r = self.client.post(f"/financas/lancamentos/{l.pk}/editar/", self.dados("0.01"))
        self.assertEqual(r.status_code, 200)
        l.refresh_from_db()
        self.assertEqual((l.valor, l.divisao.parte_outro), (Decimal("100.00"), Decimal("50.00")))
