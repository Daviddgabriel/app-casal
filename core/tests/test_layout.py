from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from core.templatetags.formato import brl, data_curta

User = get_user_model()


class LayoutTest(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12, first_name="Ana")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="Beto")
        self.client.force_login(self.a)

    def test_brl(self):
        self.assertEqual(brl(Decimal("1234.5")), "R$ 1.234,50")
        self.assertEqual(brl(Decimal("-87.4")), "− R$ 87,40")

    def test_data_curta(self):
        import datetime
        self.assertEqual(data_curta(datetime.date(2026, 12, 3)), "qui 03/12")

    def test_nav_tem_as_cinco_entradas(self):
        r = self.client.get("/tudo/")
        for t in ("Início", "Finanças", "Lembretes", "Tudo", 'aria-label="Nova anotação"', "/viagens/"):
            self.assertContains(r, t)
        self.assertNotContains(r, "em breve")

    def test_tudo_sair_e_post(self):
        self.assertContains(self.client.get("/tudo/"), 'action="/sair/"')

    def test_inicio_saudacao(self):
        r = self.client.get("/")
        self.assertContains(r, "Ana")
        self.assertRegex(r.content.decode(), r"(Bom dia|Boa tarde|Boa noite), Ana")

    def test_entrar_mostra_os_dois(self):
        self.client.logout()
        r = self.client.get("/entrar/")
        self.assertContains(r, "Ana")
        self.assertContains(r, "Beto")

    def test_entrar_erro_ptbr(self):
        self.client.logout()
        r = self.client.post("/entrar/", {"username": "a", "password": "errada"})
        self.assertContains(r, "Por favor, entre com um")

    def test_manifest_publico(self):
        self.client.logout()
        j = self.client.get("/manifest.json").json()
        self.assertEqual(j["display"], "standalone")
        self.assertEqual(j["theme_color"], "#1C1B22")
        for i in j["icons"]:  # o ícone existe de verdade e é servido sem login
            self.assertEqual(self.client.get(i["src"]).status_code, 200, i["src"])

    def test_sw_publico(self):
        self.client.logout()
        r = self.client.get("/sw.js")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r["Content-Type"].startswith("application/javascript"))

    def test_abas(self):
        from django.template.loader import render_to_string
        h = render_to_string("core/_abas.html", {"abas": [("todas", "Todas"), ("minhas", "Minhas")], "ativa": "minhas"})
        self.assertIn('<a href="?aba=minhas" class="on">Minhas</a>', h)
        self.assertIn('<a href="?aba=todas">Todas</a>', h)

    def test_sem_terceiros_e_nome_do_settings(self):
        from django.test import override_settings
        self.assertNotContains(self.client.get("/tudo/"), "fonts.googleapis")
        self.client.logout()
        self.assertNotContains(self.client.get("/entrar/"), "fonts.googleapis")
        with override_settings(NOME_APP="Xis"):
            self.assertEqual(self.client.get("/manifest.json").json()["name"], "Xis")

    def test_nome_dd_escapado_no_html_e_correto_no_manifest(self):
        self.assertContains(self.client.get("/tudo/"), "<title>Tudo · D&amp;D</title>", html=False)
        self.assertEqual(self.client.get("/manifest.json").json()["name"], "D&D")
