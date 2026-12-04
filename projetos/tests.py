from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from projetos.models import Etapa, Projeto


class ProjetoPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/projetos/"

    def criar(self, dono, visibilidade):
        return Projeto.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        e = Etapa.objects.create(projeto=obj, texto="x")
        return [("get", f"/projetos/{obj.pk}/"), ("post", f"/projetos/{obj.pk}/editar/"),
                ("post", f"/projetos/{obj.pk}/apagar/"), ("post", f"/projetos/{obj.pk}/etapas/"),
                ("post", f"/projetos/etapa/{e.pk}/alternar/"), ("post", f"/projetos/etapa/{e.pk}/apagar/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/projetos/{obj.pk}/apagar/"

    def test_proximo_passo_e_progresso(self):
        p = self.criar(self.a, "pessoal")
        self.assertEqual((p.proximo_passo(), p.progresso()), (None, (0, 0, 0)))
        e1 = Etapa.objects.create(projeto=p, texto="um", feita=True)
        e2 = Etapa.objects.create(projeto=p, texto="dois")
        Etapa.objects.create(projeto=p, texto="tres")
        self.assertEqual(p.proximo_passo(), e2)
        self.assertEqual(p.progresso(), (1, 3, 33))
        self.assertEqual(e1.projeto, p)

    def test_b_marca_etapa_de_projeto_casal(self):
        p = self.criar(self.a, "casal")
        e = Etapa.objects.create(projeto=p, texto="x")
        self.client.force_login(self.b)
        self.client.post(f"/projetos/etapa/{e.pk}/alternar/")
        e.refresh_from_db()
        self.assertTrue(e.feita)
        self.client.post(f"/projetos/{p.pk}/etapas/", {"texto": "  nova  "})
        self.assertTrue(p.etapas.filter(texto="nova").exists())
        self.client.post(f"/projetos/etapa/{e.pk}/apagar/")
        self.assertFalse(Etapa.objects.filter(pk=e.pk).exists())

    def test_etapa_vazia_nao_cria(self):
        p = self.criar(self.a, "pessoal")
        self.client.force_login(self.a)
        self.client.post(f"/projetos/{p.pk}/etapas/", {"texto": "   "})
        self.assertEqual(p.etapas.count(), 0)

    def test_nao_dono_nao_muda_visibilidade(self):
        p = self.criar(self.a, "casal")
        self.client.force_login(self.b)
        self.client.post(f"/projetos/{p.pk}/editar/", {"titulo": "novo", "situacao": "pausado", "visibilidade": "pessoal"})
        p.refresh_from_db()
        self.assertEqual((p.titulo, p.visibilidade), ("novo", "casal"))

    def test_abas_meus_e_casal(self):
        Projeto.objects.create(dono=self.a, visibilidade="casal", titulo="do-casal")
        Projeto.objects.create(dono=self.a, visibilidade="pessoal", titulo="so-meu")
        Projeto.objects.create(dono=self.b, visibilidade="pessoal", titulo="do-outro")
        self.client.force_login(self.a)
        r = self.client.get("/projetos/?aba=meus")
        self.assertContains(r, "so-meu")
        self.assertNotContains(r, "do-casal")
        self.assertNotContains(r, "do-outro")
        r = self.client.get("/projetos/?aba=casal")
        self.assertContains(r, "do-casal")
        self.assertNotContains(r, "so-meu")
        r = self.client.get("/projetos/")
        self.assertContains(r, "so-meu")
        self.assertContains(r, "do-casal")
        self.assertNotContains(r, "do-outro")
