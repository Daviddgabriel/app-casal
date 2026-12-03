import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase

from core.models import Preferencia

User = get_user_model()


class TemaTest(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12, first_name="Ana")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="Beto")
        self.client.force_login(self.a)

    def test_padrao_e_auto(self):
        r = self.client.get("/tudo/")
        self.assertContains(r, 'data-tema="auto"')
        self.assertContains(r, 'media="(prefers-color-scheme: dark)"')

    def test_escolher_escuro(self):
        r = self.client.post("/tema/", {"tema": "escuro"})
        self.assertRedirects(r, "/tudo/", fetch_redirect_response=False)
        self.assertEqual(Preferencia.objects.get(usuario=self.a).tema, "escuro")
        r = self.client.get("/tudo/")
        self.assertContains(r, 'data-tema="escuro"')
        self.assertContains(r, 'content="#121116"')
        self.assertNotContains(r, "prefers-color-scheme")

    def test_claro_fixa_meta_clara(self):
        self.client.post("/tema/", {"tema": "claro"})
        self.assertContains(self.client.get("/tudo/"), 'content="#F7F6F3"')

    def test_valor_invalido_400(self):
        self.assertEqual(self.client.post("/tema/", {"tema": "roxo"}).status_code, 400)
        self.assertEqual(self.client.post("/tema/", {}).status_code, 400)
        self.assertFalse(Preferencia.objects.filter(usuario=self.a).exists())

    def test_anonimo_vai_para_entrar(self):
        self.client.logout()
        r = self.client.post("/tema/", {"tema": "escuro"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("/entrar/"))

    def test_escolha_independente_por_usuario(self):
        self.client.post("/tema/", {"tema": "escuro"})
        self.client.force_login(self.b)
        self.assertContains(self.client.get("/tudo/"), 'data-tema="auto"')
        self.client.post("/tema/", {"tema": "claro"})
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/tudo/"), 'data-tema="escuro"')

    def test_tudo_marca_a_opcao_atual(self):
        self.client.post("/tema/", {"tema": "escuro"})
        self.assertContains(self.client.get("/tudo/"), '<button name="tema" value="escuro" class="on">')

    def test_entrar_anonimo_e_auto(self):
        self.client.logout()
        self.assertContains(self.client.get("/entrar/"), 'data-tema="auto"')

    def test_nenhum_template_com_cor_clara_fixa(self):
        proibidas = re.compile(r"#(1C1B22|ffffff|fff|FBE3E6|ECEAE5|D9D5CD|C9C6CF|FFB3C0)\b", re.I)
        ruins = []
        for f in Path(settings.BASE_DIR).glob("*/templates/**/*.html"):
            for n, linha in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if proibidas.search(linha):
                    ruins.append(f"{f.relative_to(settings.BASE_DIR)}:{n}")
        self.assertEqual(ruins, [])

    def test_entrar_sem_mix_blend_mode(self):
        self.client.logout()
        self.assertNotContains(self.client.get("/entrar/"), "mix-blend-mode")

    def test_errorlist_usa_cor_de_erro(self):
        css = (Path(settings.BASE_DIR) / "core/static/core/app.css").read_text(encoding="utf-8")
        self.assertIn(".errorlist", css)
