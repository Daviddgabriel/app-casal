from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.datas import semana
from core.testes_privacidade import PrivacidadeMixin
from fitness.models import Pesagem, Treino

SEG = semana(timezone.localdate())[0]


class TreinoPrivacidade(PrivacidadeMixin, TestCase):
    def criar(self, dono, visibilidade):
        return Treino.objects.create(dono=dono, visibilidade=visibilidade, data=SEG, descricao=f"segredo-{visibilidade}")

    @property
    def url_lista(self):
        return f"/fitness/?semana={SEG.isoformat()}"

    def urls_do_objeto(self, obj):
        return [("get", f"/fitness/{obj.pk}/editar/"), ("post", f"/fitness/{obj.pk}/editar/"),
                ("post", f"/fitness/{obj.pk}/apagar/"), ("post", f"/fitness/{obj.pk}/feito/")]

    def texto(self, obj):
        return obj.descricao

    def url_apagar(self, obj):
        return f"/fitness/{obj.pk}/apagar/"

    def treino(self, dono=None, dia=0, **kw):
        return Treino.objects.create(**{"dono": dono or self.a, "visibilidade": "pessoal", "data": SEG + timedelta(days=dia),
                                        "descricao": "t", **kw})

    def test_resumo_n_de_m_e_km(self):
        self.treino(feito=True, km=Decimal("5"))
        self.treino(feito=True, km=Decimal("4.2"), dia=1)
        self.treino(dia=2, km=Decimal("30"))
        self.client.force_login(self.a)
        r = self.client.get(self.url_lista)
        self.assertEqual((r.context["feitos"], r.context["total"], r.context["km"]), (2, 3, Decimal("9.2")))
        self.assertContains(r, "2 de 3")

    def test_aba_casal_so_casal(self):
        self.treino(descricao="meu-pessoal")
        self.treino(descricao="do-casal", visibilidade="casal")
        self.client.force_login(self.a)
        r = self.client.get(self.url_lista + "&aba=casal")
        self.assertContains(r, "do-casal")
        self.assertNotContains(r, "meu-pessoal")

    def test_repetir_copia_so_os_meus_sem_duplicar(self):
        self.treino(dia=-7 + 1, descricao="a1", feito=True, km=Decimal("3"), visibilidade="casal")
        self.treino(dono=self.b, dia=-7, descricao="b1", visibilidade="casal")
        self.client.force_login(self.a)
        for _ in range(2):
            self.client.post(f"/fitness/repetir/?semana={SEG.isoformat()}")
        novos = Treino.objects.filter(data__gte=SEG)
        self.assertEqual(novos.count(), 1)
        n = novos.get()
        self.assertEqual((n.dono, n.descricao, n.data, n.feito, n.km, n.visibilidade),
                         (self.a, "a1", SEG + timedelta(days=1), False, Decimal("3"), "casal"))

    def test_feito_alterna(self):
        t = self.treino(visibilidade="casal")
        self.client.force_login(self.b)
        self.client.post(f"/fitness/{t.pk}/feito/")
        t.refresh_from_db()
        self.assertTrue(t.feito)

    def test_feito_mantem_aba_e_ignora_aba_invalida(self):
        t = self.treino(visibilidade="casal")
        self.client.force_login(self.a)
        r = self.client.post(f"/fitness/{t.pk}/feito/", {"aba": "casal"})
        self.assertIn("aba=casal", r["Location"])
        r = self.client.post(f"/fitness/{t.pk}/feito/", {"aba": "//evil"})
        self.assertIn("aba=minha", r["Location"])
        self.assertNotIn("evil", r["Location"])

    def test_salvar_apagar_repetir_mantem_aba(self):
        self.client.force_login(self.a)
        r = self.client.post("/fitness/novo/", {"data": SEG.isoformat(), "descricao": "x", "aba": "casal"})
        self.assertIn("aba=casal", r["Location"])
        t = Treino.objects.get()
        r = self.client.post(f"/fitness/repetir/?semana={SEG.isoformat()}", {"aba": "casal"})
        self.assertIn("aba=casal", r["Location"])
        r = self.client.post(f"/fitness/{t.pk}/apagar/", {"aba": "casal"})
        self.assertIn("aba=casal", r["Location"])

    def test_km_negativo_recusado(self):
        self.client.force_login(self.a)
        r = self.client.post("/fitness/novo/", {"data": SEG.isoformat(), "descricao": "x", "km": "-1"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Treino.objects.exists())


class PesoTeste(PrivacidadeMixin, TestCase):
    """Pesagem não é Conteudo: só o usuário vê/apaga. Reaproveita só o setUp do mixin."""
    url_lista = "/fitness/"

    # sobrescreve os testes herdados, que pressupõem Conteudo
    def criar(self, dono, visibilidade):
        return Pesagem.objects.create(usuario=dono, data=timezone.localdate(), kg=Decimal("81.4"))

    def urls_do_objeto(self, obj):
        return [("post", f"/fitness/peso/{obj.pk}/apagar/")]

    def texto(self, obj):
        return "81,4"

    def url_apagar(self, obj):
        return f"/fitness/peso/{obj.pk}/apagar/"

    def test_os_dois_veem_casal_e_casa(self):
        pass  # peso nunca é compartilhado

    def test_peso_so_do_dono(self):
        self.client.force_login(self.a)
        self.client.post("/fitness/peso/", {"data": timezone.localdate().isoformat(), "kg": "81.4"})
        p = Pesagem.objects.get()
        self.assertContains(self.client.get("/fitness/"), "81,4")
        self.client.force_login(self.b)
        for u in ("/fitness/", "/fitness/?aba=casal"):
            self.assertNotContains(self.client.get(u), "81,4")
        self.assertEqual(self.client.post(f"/fitness/peso/{p.pk}/apagar/").status_code, 404)
        self.assertTrue(Pesagem.objects.exists())

    def test_peso_diferenca(self):
        hoje = timezone.localdate()
        Pesagem.objects.create(usuario=self.a, data=hoje - timedelta(days=1), kg=Decimal("82.0"))
        Pesagem.objects.create(usuario=self.a, data=hoje, kg=Decimal("81.4"))
        self.client.force_login(self.a)
        r = self.client.get("/fitness/")
        self.assertContains(r, "81,4")
        self.assertContains(r, "−0,6")

    def test_peso_invalido(self):
        self.client.force_login(self.a)
        for kg in ("0", "500"):
            self.client.post("/fitness/peso/", {"data": timezone.localdate().isoformat(), "kg": kg})
        self.assertFalse(Pesagem.objects.exists())

    def test_peso_com_data_futura_recusado(self):
        self.client.force_login(self.a)
        amanha = timezone.localdate() + timedelta(days=1)
        r = self.client.post("/fitness/peso/", {"data": amanha.isoformat(), "kg": "70"}, follow=True)
        self.assertContains(r, "Peso não salvo")
        self.assertFalse(Pesagem.objects.exists())
