from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from futuro.models import Plano
from metas.models import Meta
from projetos.models import Etapa, Projeto


class PlanoPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/futuro/"

    def criar(self, dono, visibilidade):
        return Plano.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}", ano=2030)

    def urls_do_objeto(self, obj):
        return [("get", f"/futuro/{obj.pk}/editar/"), ("post", f"/futuro/{obj.pk}/editar/"),
                ("post", f"/futuro/{obj.pk}/apagar/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/futuro/{obj.pk}/apagar/"

    def plano(self, **kw):
        return Plano.objects.create(**{"dono": self.a, "titulo": "p", "ano": 2030, **kw})

    def test_agrupa_por_ano_em_ordem(self):
        self.plano(titulo="Zeta", ano=2030, visibilidade="casal")
        self.plano(titulo="Beta", ano=2027, visibilidade="casal")
        self.plano(titulo="Alfa", ano=2030, visibilidade="casal")
        self.client.force_login(self.b)
        html = self.client.get("/futuro/").content.decode()
        self.assertLess(html.index("2027"), html.index("2030"))
        self.assertLess(html.index("Alfa"), html.index("Zeta"))
        self.assertEqual(html.count(">2030<"), 1)

    def test_mostra_andamento_e_botoes_de_criar(self):
        m = Meta.objects.create(dono=self.a, titulo="Meta ligada", alvo=10, atual=5, visibilidade="casal")
        p = Projeto.objects.create(dono=self.a, titulo="Proj ligado", visibilidade="casal")
        Etapa.objects.create(projeto=p, texto="e", feita=True)
        self.plano(visibilidade="casal", meta=m, projeto=p)
        self.plano(titulo="Sem nada", visibilidade="casal")
        self.client.force_login(self.b)
        html = self.client.get("/futuro/").content.decode()
        self.assertIn("Meta ligada", html)
        self.assertIn("50%", html)
        self.assertIn("Proj ligado", html)
        self.assertIn("100%", html)
        self.assertIn("/metas/nova/?plano=", html)
        self.assertIn("/projetos/novo/?plano=", html)

    def test_plano_casal_nao_mostra_meta_pessoal(self):
        m = Meta.objects.create(dono=self.a, titulo="meta-secreta", alvo=10, atual=7, visibilidade="pessoal")
        pr = Projeto.objects.create(dono=self.a, titulo="proj-secreto", visibilidade="pessoal")
        p = self.plano(visibilidade="pessoal", meta=m, projeto=pr)
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/futuro/"), "meta-secreta")
        p.visibilidade = "casal"
        p.save()
        self.client.force_login(self.b)
        r = self.client.get("/futuro/")
        self.assertNotContains(r, "meta-secreta")
        self.assertNotContains(r, "proj-secreto")
        self.assertNotContains(r, "70%")
        self.client.force_login(self.a)  # nem o dono vê o item pessoal num plano do casal
        self.assertNotContains(self.client.get("/futuro/"), "meta-secreta")

    def test_form_so_oferece_itens_elegiveis_e_descarta_ligacao_indevida(self):
        m = Meta.objects.create(dono=self.a, titulo="meta-secreta", alvo=10, visibilidade="pessoal")
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/futuro/novo/"), "meta-secreta")
        r = self.client.post("/futuro/novo/", {"titulo": "X", "ano": 2031, "visibilidade": "casal", "meta": m.pk})
        self.assertEqual(r.status_code, 302)
        self.assertIsNone(Plano.objects.get(titulo="X").meta)

    def test_ano_fora_do_intervalo_e_recusado(self):
        self.client.force_login(self.a)
        r = self.client.post("/futuro/novo/", {"titulo": "X", "ano": 1999})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Plano.objects.exists())

    def test_outro_usuario_edita_conteudo_mas_nao_muda_visibilidade(self):
        p = self.plano(visibilidade="casal")
        self.client.force_login(self.b)
        r = self.client.post(f"/futuro/{p.pk}/editar/", {"titulo": "Novo", "ano": 2040, "visibilidade": "pessoal"})
        self.assertEqual(r.status_code, 302)
        p.refresh_from_db()
        self.assertEqual((p.titulo, p.ano, p.visibilidade), ("Novo", 2040, "casal"))

    def test_criar_meta_a_partir_do_plano_liga(self):
        p = self.plano(visibilidade="casal")
        self.client.force_login(self.b)
        r = self.client.get(f"/metas/nova/?plano={p.pk}")
        self.assertContains(r, 'value="casal" selected')
        r = self.client.post(f"/metas/nova/?plano={p.pk}", {"titulo": "M", "alvo": "10", "visibilidade": "casal"})
        self.assertRedirects(r, "/futuro/", fetch_redirect_response=False)
        p.refresh_from_db()
        self.assertEqual(p.meta.titulo, "M")

    def test_criar_projeto_a_partir_do_plano_liga(self):
        p = self.plano(visibilidade="casal")
        self.client.force_login(self.b)
        r = self.client.post(f"/projetos/novo/?plano={p.pk}", {"titulo": "P", "situacao": "ideia", "visibilidade": "casal"})
        self.assertRedirects(r, "/futuro/", fetch_redirect_response=False)
        p.refresh_from_db()
        self.assertEqual(p.projeto.titulo, "P")

    def test_item_pessoal_nao_liga_a_plano_do_casal(self):
        p = self.plano(visibilidade="casal")
        self.client.force_login(self.a)
        r = self.client.post(f"/metas/nova/?plano={p.pk}", {"titulo": "M", "alvo": "10", "visibilidade": "pessoal"})
        self.assertEqual(r.status_code, 302)
        self.assertNotEqual(r.url, "/futuro/")
        p.refresh_from_db()
        self.assertIsNone(p.meta)

    def test_plano_de_outro_pessoal_no_parametro_e_ignorado(self):
        p = self.plano(visibilidade="pessoal")
        self.client.force_login(self.b)
        r = self.client.post(f"/metas/nova/?plano={p.pk}", {"titulo": "M", "alvo": "10", "visibilidade": "casal"})
        self.assertEqual(r.status_code, 302)
        self.assertNotEqual(r.url, "/futuro/")
        p.refresh_from_db()
        self.assertIsNone(p.meta)
        self.assertEqual(self.client.get("/projetos/novo/?plano=abc").status_code, 200)
