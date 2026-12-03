"""Harness de privacidade. Mixin simples (não é TestCase); combine com TestCase:

    class NotaPrivacidade(PrivacidadeMixin, TestCase):
        url_lista = "/notas/"
        def criar(self, dono, visibilidade): return Nota.objects.create(dono=dono, visibilidade=visibilidade, texto=f"segredo-{visibilidade}")
        def urls_do_objeto(self, obj): return [("get", f"/notas/{obj.pk}/"), ("post", f"/notas/{obj.pk}/apagar/")]
        def texto(self, obj): return obj.texto
        def url_apagar(self, obj): return f"/notas/{obj.pk}/apagar/"

O mixin cria self.a e self.b no setUp (chame super().setUp() se sobrescrever).
"""
from django.contrib.auth import get_user_model


class PrivacidadeMixin:
    def setUp(self):
        super().setUp()
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="B")

    def test_b_nao_ve_pessoal_de_a_na_lista(self):
        obj = self.criar(self.a, "pessoal")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(self.url_lista), self.texto(obj))

    def test_b_recebe_404_em_toda_url_do_pessoal_de_a(self):
        obj = self.criar(self.a, "pessoal")
        self.client.force_login(self.b)
        for metodo, url in self.urls_do_objeto(obj):
            self.assertEqual(getattr(self.client, metodo)(url).status_code, 404, url)

    def test_os_dois_veem_casal_e_casa(self):
        for vis in ("casal", "casa"):
            obj = self.criar(self.a, vis)
            self.client.force_login(self.b)
            self.assertContains(self.client.get(self.url_lista), self.texto(obj))
            obj.delete()  # cada visibilidade é testada sozinha, sem herdar a lista da anterior

    def test_so_o_dono_apaga(self):
        obj = self.criar(self.a, "casal")
        self.client.force_login(self.b)
        self.assertEqual(self.client.post(self.url_apagar(obj)).status_code, 404)
