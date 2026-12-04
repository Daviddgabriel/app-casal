from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from core.testes_privacidade import PrivacidadeMixin
from investimentos.calculo import movimentar, resumo
from investimentos.models import Investimento, Movimento


class InvestimentoPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/investimentos/?aba=casal"

    def criar(self, dono, visibilidade):
        return Investimento.objects.create(dono=dono, visibilidade=visibilidade, nome=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        p = f"/investimentos/{obj.pk}/"
        return [("get", p + "editar/"), ("post", p + "editar/"), ("post", p + "apagar/"),
                ("post", p + "movimento/"), ("post", p + "atualizar/")]

    def texto(self, obj):
        return obj.nome

    def url_apagar(self, obj):
        return f"/investimentos/{obj.pk}/apagar/"

    def test_pessoal_aparece_so_na_aba_meus_do_dono(self):
        self.criar(self.a, "pessoal")
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/investimentos/"), "segredo-pessoal")


class Calculo(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = U.objects.create_user("b", password="x" * 12, first_name="B")

    def inv(self, dono=None, vis="pessoal", valor="0"):
        return Investimento.objects.create(dono=dono or self.a, visibilidade=vis, nome="X", valor_atual=Decimal(valor))

    def test_aporte_soma_resgate_subtrai_e_aportado_no_mes(self):
        i = self.inv()
        hoje = timezone.localdate()
        movimentar(i, self.a, Decimal("100"), hoje)
        movimentar(i, self.a, Decimal("-30"), hoje)
        movimentar(i, self.a, Decimal("50"), date(2020, 1, 1))
        i.refresh_from_db()
        self.assertEqual(i.valor_atual, Decimal("120"))
        r = resumo(self.a, "meus")
        self.assertEqual((r["total"], r["aportado_mes"]), (Decimal("120"), Decimal("100")))
        self.assertEqual(len(r["ultimos"]), 2)  # só aportes

    def test_resgate_maior_que_saldo_zero_e_negativo_recusados(self):
        i = self.inv(valor="50")
        for v in (Decimal("-50.01"), Decimal("0")):
            with self.assertRaises(ValidationError):
                movimentar(i, self.a, v, timezone.localdate())
        self.client.force_login(self.a)
        r = self.client.post(f"/investimentos/{i.pk}/movimento/", {"tipo": "resgate", "valor": "80", "data": "2026-12-03"})
        self.assertContains(r, "maior que o valor atual")
        for v in ("0", "-5"):
            self.client.post(f"/investimentos/{i.pk}/movimento/", {"tipo": "aporte", "valor": v, "data": "2026-12-03"})
        i.refresh_from_db()
        self.assertEqual(i.valor_atual, Decimal("50"))
        self.assertFalse(Movimento.objects.exists())

    def test_atualizar_valor_nao_vira_aporte(self):
        i = self.inv(valor="10")
        self.client.force_login(self.a)
        self.client.post(f"/investimentos/{i.pk}/atualizar/", {"valor": "999.50"})
        i.refresh_from_db()
        self.assertEqual(i.valor_atual, Decimal("999.50"))
        self.assertFalse(Movimento.objects.exists())
        self.assertEqual(resumo(self.a, "meus")["aportado_mes"], 0)

    def test_resumo_casal_nao_soma_pessoal(self):
        self.inv(self.a, "pessoal", "100")
        self.inv(self.b, "pessoal", "7")
        self.inv(self.b, "casal", "30")
        self.inv(self.a, "casa", "20")
        self.assertEqual(resumo(self.a, "casal")["total"], Decimal("50"))
        self.assertEqual(resumo(self.a, "meus")["total"], Decimal("100"))

    def test_b_aporta_em_casal_e_pct(self):
        i = self.inv(self.a, "casal", "100")
        self.inv(self.a, "casal", "50")
        self.client.force_login(self.b)
        self.client.post(f"/investimentos/{i.pk}/movimento/", {"tipo": "aporte", "valor": "10", "data": "2026-12-03"})
        i.refresh_from_db()
        self.assertEqual((i.valor_atual, Movimento.objects.get().autor), (Decimal("110"), self.b))
        self.assertEqual([p for _, p in resumo(self.b, "casal")["itens"]], [100, 45])

    def test_editar_nao_muda_valor_atual(self):
        i = self.inv(valor="10")
        self.client.force_login(self.a)
        self.client.post(f"/investimentos/{i.pk}/editar/", {"nome": "Novo", "tipo": "reserva", "valor_atual": "999"})
        i.refresh_from_db()
        self.assertEqual((i.nome, i.valor_atual), ("Novo", Decimal("10")))

    def test_valor_negativo_recusado_na_criacao_e_na_atualizacao(self):
        self.client.force_login(self.a)
        r = self.client.post("/investimentos/novo/", {"nome": "N", "tipo": "outro", "valor_atual": "-500"})
        self.assertContains(r, "maior ou igual a 0")
        self.assertFalse(Investimento.objects.exists())
        i = self.inv(valor="10")
        r = self.client.post(f"/investimentos/{i.pk}/atualizar/", {"valor": "-1"})
        self.assertContains(r, "maior ou igual a 0")
        i.refresh_from_db()
        self.assertEqual(i.valor_atual, Decimal("10"))

    def test_aporte_de_um_centavo_aceito(self):
        i = self.inv()
        self.client.force_login(self.a)
        self.client.post(f"/investimentos/{i.pk}/movimento/", {"tipo": "aporte", "valor": "0.01", "data": "2026-12-03"})
        i.refresh_from_db()
        self.assertEqual(i.valor_atual, Decimal("0.01"))
