from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.datas import semana
from core.testes_privacidade import PrivacidadeMixin
from estudos.models import Estudo, Sessao


class EstudoPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/estudos/"

    def criar(self, dono, visibilidade):
        return Estudo.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("get", f"/estudos/{obj.pk}/editar/"), ("post", f"/estudos/{obj.pk}/editar/"),
                ("post", f"/estudos/{obj.pk}/apagar/"), ("post", f"/estudos/{obj.pk}/sessao/"),
                ("post", f"/estudos/{obj.pk}/progresso/"),
                ("post", f"/estudos/sessao/{Sessao.objects.create(estudo=obj, data=timezone.localdate(), minutos=10).pk}/apagar/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/estudos/{obj.pk}/apagar/"

    def estudo(self, **kw):
        return Estudo.objects.create(**{"dono": self.a, "titulo": "e", **kw})

    def test_apagar_sessao(self):
        e = self.estudo(unidade="h")
        s = Sessao.objects.create(estudo=e, data=timezone.localdate(), minutos=45)
        self.client.force_login(self.a)
        self.assertContains(self.client.get(f"/estudos/{e.pk}/editar/"), "45 min")
        self.assertRedirects(self.client.post(f"/estudos/sessao/{s.pk}/apagar/"), f"/estudos/{e.pk}/editar/", fetch_redirect_response=False)
        self.assertFalse(Sessao.objects.exists())

    def test_horas_vem_das_sessoes(self):
        e = self.estudo(unidade="h", alvo=Decimal("4"))
        for m in (90, 30):
            Sessao.objects.create(estudo=e, data=timezone.localdate(), minutos=m)
        self.assertEqual(e.feito(), Decimal("2.0"))
        self.assertEqual(e.progresso(), 50)

    def test_progresso_manual_somar_e_definir(self):
        e = self.estudo(unidade="aulas", alvo=Decimal("10"), atual=Decimal("1"))
        self.client.force_login(self.a)
        self.client.post(f"/estudos/{e.pk}/progresso/", {"modo": "somar", "valor": "2"})
        e.refresh_from_db()
        self.assertEqual(e.atual, 3)
        self.client.post(f"/estudos/{e.pk}/progresso/", {"modo": "definir", "valor": "9"})
        e.refresh_from_db()
        self.assertEqual((e.atual, e.progresso()), (9, 90))
        r = self.client.post(f"/estudos/{e.pk}/progresso/", {"modo": "somar", "valor": "0"}, follow=True)
        self.assertContains(r, "Valor não salvo")  # volta para a lista com aviso, não página de erro
        r = self.client.post(f"/estudos/{e.pk}/progresso/", {"modo": "definir", "valor": "9999999999.99"})
        self.client.post(f"/estudos/{e.pk}/progresso/", {"modo": "somar", "valor": "1"})  # passaria de 12 dígitos: recusado, sem 500
        e.refresh_from_db()
        self.assertEqual(e.atual, Decimal("9999999999.99"))

    def test_sessao_invalida_recusada(self):
        e = self.estudo()
        self.client.force_login(self.a)
        for m in ("0", "-5", "1441"):
            r = self.client.post(f"/estudos/{e.pk}/sessao/", {"data": timezone.localdate().isoformat(), "minutos": m})
            self.assertRedirects(r, "/estudos/", fetch_redirect_response=False)
        self.assertContains(self.client.get("/estudos/"), "Sessão não salva")
        self.assertFalse(Sessao.objects.exists())

    def test_sem_alvo_sem_barra(self):
        e = self.estudo()
        self.assertIsNone(e.progresso())
        self.client.force_login(self.a)
        r = self.client.get("/estudos/")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'class="bar"')

    def test_quadro_e_semana(self):
        hoje = timezone.localdate()
        e = self.estudo()
        Sessao.objects.create(estudo=e, data=hoje, minutos=40)
        Sessao.objects.create(estudo=e, data=hoje - timedelta(days=3), minutos=20)
        Sessao.objects.create(estudo=e, data=hoje - timedelta(days=40), minutos=500)  # fora das 5 semanas
        outro = Estudo.objects.create(dono=self.b, titulo="b")
        Sessao.objects.create(estudo=outro, data=hoje, minutos=999)  # pessoal de B: não conta
        self.client.force_login(self.a)
        c = self.client.get("/estudos/").context
        self.assertEqual(len(c["quadro"]), 35)
        self.assertEqual(c["quadro"][-1 - (6 - hoje.weekday())][0], hoje)
        self.assertEqual(c["dias_estudados"], 2)
        self.assertEqual(dict(c["quadro"])[hoje], 2)
        seg = semana(hoje)[0]
        esperado = 40 + (20 if hoje - timedelta(days=3) >= seg else 0)
        self.assertEqual(c["semana_min"], esperado)

    def test_novo_estudo_e_pessoal(self):
        self.client.force_login(self.a)
        self.client.post("/estudos/novo/", {"titulo": "Inglês", "visibilidade": "casal"})
        e = Estudo.objects.get()
        self.assertEqual(e.visibilidade, "pessoal")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get("/estudos/"), "Inglês")
