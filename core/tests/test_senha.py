from django.contrib.auth import get_user_model
from django.test import TestCase

from core.models import Preferencia


class SenhaProvisoria(TestCase):
    def setUp(self):
        self.u = get_user_model().objects.create_user("d", password="12345678", first_name="D")
        Preferencia.objects.create(usuario=self.u, trocar_senha=True)
        self.client.force_login(self.u)

    def test_qualquer_tela_leva_para_trocar_senha(self):
        for url in ("/", "/notas/", "/financas/"):
            self.assertRedirects(self.client.get(url), "/senha/", fetch_redirect_response=False)
        self.assertContains(self.client.get("/senha/"), "Sua senha é provisória")

    def test_senha_fraca_recusada_e_continua_presa(self):
        r = self.client.post("/senha/", {"old_password": "12345678", "new_password1": "87654321", "new_password2": "87654321"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Preferencia.objects.get(usuario=self.u).trocar_senha)

    def test_troca_libera_o_app(self):
        r = self.client.post("/senha/", {"old_password": "12345678", "new_password1": "Girassol-azul7", "new_password2": "Girassol-azul7"})
        self.assertRedirects(r, "/", fetch_redirect_response=False)
        self.assertFalse(Preferencia.objects.get(usuario=self.u).trocar_senha)
        self.assertEqual(self.client.get("/notas/").status_code, 200)
        self.u.refresh_from_db()
        self.assertTrue(self.u.check_password("Girassol-azul7"))

    def test_sem_flag_nao_redireciona(self):
        Preferencia.objects.filter(usuario=self.u).update(trocar_senha=False)
        self.assertEqual(self.client.get("/notas/").status_code, 200)


class EntrarSemNext(TestCase):
    def test_login_direto_vai_para_o_inicio(self):
        get_user_model().objects.create_user("z", password="x" * 12)
        r = self.client.post("/entrar/", {"username": "z", "password": "x" * 12})
        self.assertRedirects(r, "/", fetch_redirect_response=False)
