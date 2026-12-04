from decimal import Decimal

from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from metas.models import Meta
from viagens.forms import ViagemForm
from viagens.models import Ponto, Viagem


class ViagemPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/viagens/"

    def criar(self, dono, visibilidade):
        v = Viagem.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}")
        self.ponto = Ponto.objects.create(viagem=v, texto="p", pro=True, autor=dono)
        return v

    def urls_do_objeto(self, obj):
        p = obj.pontos.first().pk
        return [("get", f"/viagens/{obj.pk}/"), ("get", f"/viagens/{obj.pk}/editar/"), ("post", f"/viagens/{obj.pk}/editar/"),
                ("post", f"/viagens/{obj.pk}/apagar/"), ("post", f"/viagens/{obj.pk}/quero/"),
                ("post", f"/viagens/{obj.pk}/situacao/"), ("post", f"/viagens/{obj.pk}/ponto/"),
                ("post", f"/viagens/ponto/{p}/apagar/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/viagens/{obj.pk}/apagar/"


class ViagemFluxo(PrivacidadeMixin, TestCase):
    url_lista = "/viagens/"
    criar = ViagemPrivacidade.criar
    urls_do_objeto = ViagemPrivacidade.urls_do_objeto
    texto = ViagemPrivacidade.texto
    url_apagar = ViagemPrivacidade.url_apagar

    def nova(self, **kw):
        return Viagem.objects.create(dono=self.a, visibilidade="casal", titulo="Chapada", **kw)

    def test_pros_e_contras_com_autor(self):
        v = self.nova()
        self.client.force_login(self.b)
        r = self.client.post(f"/viagens/{v.pk}/ponto/", {"texto": "Chuva", "pro": ""})
        self.assertRedirects(r, f"/viagens/{v.pk}/", fetch_redirect_response=False)
        self.client.post(f"/viagens/{v.pk}/ponto/", {"texto": "Cachoeira", "pro": "1"})
        p = Ponto.objects.get(texto="Chuva")
        self.assertEqual((p.pro, p.autor), (False, self.b))
        r = self.client.get(f"/viagens/{v.pk}/")
        self.assertContains(r, "Chuva")
        self.assertContains(r, "Cachoeira")
        self.assertContains(r, 'font-size:8px">B<')
        lista = self.client.get("/viagens/").content.decode()
        self.assertIn("1 prós", lista)
        self.assertIn("1 contras", lista)

    def test_apagar_ponto_so_autor_ou_dono(self):
        v = self.nova()
        de_a = Ponto.objects.create(viagem=v, texto="do A", pro=True, autor=self.a)
        de_b = Ponto.objects.create(viagem=v, texto="do B", pro=False, autor=self.b)
        outro = Ponto.objects.create(viagem=v, texto="do B 2", pro=False, autor=self.b)
        self.client.force_login(self.b)
        self.assertEqual(self.client.post(f"/viagens/ponto/{de_a.pk}/apagar/").status_code, 404)
        self.assertEqual(self.client.post(f"/viagens/ponto/{de_b.pk}/apagar/").status_code, 302)
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(f"/viagens/ponto/{outro.pk}/apagar/").status_code, 302)
        self.assertEqual(list(v.pontos.all()), [de_a])

    def test_decidir_vamos_exige_os_dois(self):
        v = self.nova()
        v.querem.add(self.a)
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(f"/viagens/{v.pk}/situacao/", {"para": "decidida"}).status_code, 400)
        v.querem.add(self.b)
        r = self.client.post(f"/viagens/{v.pk}/situacao/", {"para": "decidida"})
        self.assertRedirects(r, f"/viagens/{v.pk}/", fetch_redirect_response=False)
        v.refresh_from_db()
        self.assertEqual(v.situacao, "decidida")

    def test_guardado_da_meta_casal(self):
        m = Meta.objects.create(dono=self.a, visibilidade="casal", titulo="Cofre", alvo=5000, unidade="R$", atual=1900)
        v = self.nova(meta=m)
        self.client.force_login(self.b)
        self.assertContains(self.client.get(f"/viagens/{v.pk}/"), "R$ 1.900,00")

    def test_meta_que_virou_pessoal_some(self):
        m = Meta.objects.create(dono=self.a, visibilidade="casal", titulo="Cofre-secreto", alvo=5000, unidade="R$", atual=1900)
        v = self.nova(meta=m)
        self.assertEqual(v.guardado(), Decimal("1900"))
        m.visibilidade = "pessoal"
        m.save()
        self.assertIsNone(Viagem.objects.get(pk=v.pk).guardado())
        for u in (self.b, self.a):
            self.client.force_login(u)
            r = self.client.get(f"/viagens/{v.pk}/")
            self.assertNotContains(r, "Cofre-secreto")
            self.assertNotContains(r, "1.900,00")

    def test_form_nao_oferece_meta_pessoal_nem_sem_rs(self):
        ok = Meta.objects.create(dono=self.a, visibilidade="casal", titulo="ok", alvo=1, unidade="R$")
        pessoal = Meta.objects.create(dono=self.a, visibilidade="pessoal", titulo="pessoal", alvo=1, unidade="R$")
        livros = Meta.objects.create(dono=self.a, visibilidade="casal", titulo="livros", alvo=1, unidade="livros")
        f = ViagemForm(usuario=self.b)
        self.assertEqual(list(f.fields["meta"].queryset), [ok])
        f = ViagemForm({"titulo": "X", "meta": pessoal.pk}, usuario=self.a)
        self.assertFalse(f.is_valid())
        f = ViagemForm({"titulo": "X", "meta": livros.pk}, usuario=self.a)
        self.assertFalse(f.is_valid())
        f = ViagemForm({"titulo": "X", "meta": ok.pk}, usuario=self.a)
        self.assertTrue(f.is_valid())

    def test_nova_viagem_e_do_casal(self):
        self.client.force_login(self.a)
        r = self.client.post("/viagens/novo/", {"titulo": "Japão", "dias": 20, "visibilidade": "pessoal"})
        self.assertEqual(r.status_code, 302)
        v = Viagem.objects.get(titulo="Japão")
        self.assertEqual((v.visibilidade, v.dono, v.situacao), ("casal", self.a, "ideia"))
