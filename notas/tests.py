from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from notas.models import Nota


class NotaPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/notas/"

    def criar(self, dono, visibilidade):
        return Nota.objects.create(dono=dono, visibilidade=visibilidade, texto=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("get", f"/notas/{obj.pk}/editar/"), ("post", f"/notas/{obj.pk}/editar/"),
                ("post", f"/notas/{obj.pk}/apagar/")]

    def texto(self, obj):
        return obj.texto

    def url_apagar(self, obj):
        return f"/notas/{obj.pk}/apagar/"

    def test_aba_casa_mostra_so_casa(self):
        self.criar(self.a, "casal")
        self.criar(self.a, "casa")
        self.client.force_login(self.b)
        r = self.client.get("/notas/?aba=casa")
        self.assertContains(r, "segredo-casa")
        self.assertNotContains(r, "segredo-casal")

    def test_aba_minhas_so_pessoal_do_proprio(self):
        self.criar(self.a, "pessoal")
        self.criar(self.a, "casal")
        self.criar(self.b, "pessoal")
        self.client.force_login(self.a)
        r = self.client.get("/notas/?aba=minhas")
        self.assertContains(r, "segredo-pessoal")
        self.assertNotContains(r, "segredo-casal")

    def test_busca_combina_com_aba(self):
        Nota.objects.create(dono=self.a, visibilidade="casa", titulo="Wi-Fi", texto="abc")
        Nota.objects.create(dono=self.a, visibilidade="casa", texto="outra")
        Nota.objects.create(dono=self.a, visibilidade="casal", texto="abc casal")
        self.client.force_login(self.a)
        r = self.client.get("/notas/?aba=casa&q=wi-fi")
        self.assertContains(r, "abc")
        self.assertNotContains(r, "outra")
        self.assertNotContains(r, "abc casal")

    def test_vazio(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/notas/"), "Nenhuma anotação ainda.")

    def test_criar_redireciona_e_dono_e_pessoal_por_padrao(self):
        self.client.force_login(self.a)
        r = self.client.post("/notas/nova/", {"texto": "oi"})
        self.assertRedirects(r, "/notas/")
        n = Nota.objects.get()
        self.assertEqual((n.dono, n.visibilidade), (self.a, "pessoal"))

    def test_apagar_get_405_e_dono_apaga(self):
        n = self.criar(self.a, "casal")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.url_apagar(n)).status_code, 405)
        self.assertRedirects(self.client.post(self.url_apagar(n)), "/notas/")
        self.assertFalse(Nota.objects.exists())

    def test_b_edita_texto_de_nota_casal_mas_nao_muda_visibilidade(self):
        n = Nota.objects.create(dono=self.a, visibilidade="casal", texto="x")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(f"/notas/{n.id}/editar/"), 'name="visibilidade"')
        self.client.post(f"/notas/{n.id}/editar/", {"texto": "y", "visibilidade": "pessoal"})
        n.refresh_from_db()
        self.assertEqual((n.texto, n.visibilidade), ("y", "casal"))

    def test_dono_muda_visibilidade(self):
        n = Nota.objects.create(dono=self.a, visibilidade="casal", texto="x")
        self.client.force_login(self.a)
        self.client.post(f"/notas/{n.id}/editar/", {"texto": "x", "visibilidade": "casa"})
        n.refresh_from_db()
        self.assertEqual(n.visibilidade, "casa")
