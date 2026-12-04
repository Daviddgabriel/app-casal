from django.contrib.auth import get_user_model
from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from core.votos import resumo
from desejos.models import Ideia


class IdeiaPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/desejos/"

    def criar(self, dono, visibilidade):
        return Ideia.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("get", f"/desejos/{obj.pk}/editar/"), ("post", f"/desejos/{obj.pk}/editar/"),
                ("post", f"/desejos/{obj.pk}/apagar/"), ("post", f"/desejos/{obj.pk}/quero/"),
                ("post", f"/desejos/{obj.pk}/situacao/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/desejos/{obj.pk}/apagar/"


class IdeiaFluxo(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="B")

    def nova(self):
        return Ideia.objects.create(dono=self.a, visibilidade="casal", titulo="Caiaque")

    def test_nova_ideia_e_do_casal(self):
        self.client.force_login(self.a)
        r = self.client.post("/desejos/novo/", {"titulo": "Pão", "visibilidade": "pessoal"})
        self.assertEqual(r.status_code, 302)
        i = Ideia.objects.get(titulo="Pão")
        self.assertEqual((i.visibilidade, i.dono, i.situacao), ("casal", self.a, "ideia"))

    def test_quero_alterna_so_o_meu(self):
        i = self.nova()
        i.querem.add(self.b)
        self.client.force_login(self.a)
        self.client.post(f"/desejos/{i.pk}/quero/")
        self.assertEqual(set(i.querem.all()), {self.a, self.b})
        self.client.post(f"/desejos/{i.pk}/quero/")
        self.assertEqual(set(i.querem.all()), {self.b})

    def test_quero_nao_segue_referer_externo(self):
        i = self.nova()
        self.client.force_login(self.a)
        r = self.client.post(f"/desejos/{i.pk}/quero/", HTTP_REFERER="http://evil.example/")
        self.assertEqual(r["Location"], "/desejos/")
        r = self.client.post(f"/desejos/{i.pk}/quero/", {"aba": "decididas"}, HTTP_REFERER="http://evil.example/")
        self.assertEqual(r["Location"], "/desejos/?aba=decididas")

    def test_texto_dos_votos(self):
        i = self.nova()
        self.assertEqual(resumo(i)["texto"], "Ninguém marcou ainda")
        i.querem.add(self.a)
        r = resumo(i)
        self.assertEqual((r["texto"], r["os_dois"]), ("Só A quis", False))
        self.assertEqual([q for _, q in r["itens"]], [True, False])
        i.querem.add(self.b)
        r = resumo(i)
        self.assertEqual((r["texto"], r["os_dois"]), ("Os dois querem", True))

    def test_decidir_exige_os_dois(self):
        i = self.nova()
        i.querem.add(self.a)
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(f"/desejos/{i.pk}/situacao/", {"para": "decidida"}).status_code, 400)
        i.refresh_from_db()
        self.assertEqual(i.situacao, "ideia")
        i.querem.add(self.b)
        self.assertEqual(self.client.post(f"/desejos/{i.pk}/situacao/", {"para": "decidida"}).status_code, 302)
        i.refresh_from_db()
        self.assertEqual(i.situacao, "decidida")

    def test_feita_so_depois_de_decidida(self):
        i = self.nova()
        i.querem.add(self.a, self.b)
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(f"/desejos/{i.pk}/situacao/", {"para": "feita"}).status_code, 400)
        self.client.post(f"/desejos/{i.pk}/situacao/", {"para": "decidida"})
        self.assertEqual(self.client.post(f"/desejos/{i.pk}/situacao/", {"para": "feita"}).status_code, 302)
        i.refresh_from_db()
        self.assertEqual(i.situacao, "feita")
        self.assertEqual(self.client.post(f"/desejos/{i.pk}/situacao/", {"para": "xis"}).status_code, 400)

    def test_abas_por_situacao(self):
        Ideia.objects.create(dono=self.a, visibilidade="casal", titulo="ideia-x")
        Ideia.objects.create(dono=self.a, visibilidade="casal", titulo="decidida-x", situacao="decidida")
        self.client.force_login(self.a)
        r = self.client.get("/desejos/?aba=decididas")
        self.assertContains(r, "decidida-x")
        self.assertNotContains(r, "ideia-x")
        self.assertContains(self.client.get("/desejos/"), "ideia-x")
