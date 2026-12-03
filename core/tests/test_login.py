from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase

from core.usuarios import outro

User = get_user_model()


class LoginTest(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="B")

    def test_anonimo_vai_para_entrar(self):
        r = self.client.get("/")
        self.assertRedirects(r, "/entrar/?next=/", fetch_redirect_response=False)

    def test_logado_ve_inicio(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_admin_nao_existe(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get("/admin/").status_code, 404)

    def test_sair(self):
        self.client.force_login(self.a)
        r = self.client.post("/sair/")
        self.assertRedirects(r, "/entrar/", fetch_redirect_response=False)

    def test_outro(self):
        self.assertEqual(outro(self.a), self.b)

    def test_outro_ignora_inativo(self):
        self.b.is_active = False
        self.b.save()
        self.assertIsNone(outro(self.a))

    def test_terceiro_usuario_recusado(self):
        with self.assertRaises(CommandError):
            call_command("criar_usuario", "c", "C", senha="x" * 12)

    def test_cria_usuario_com_nome(self):
        User.objects.filter(username="b").delete()
        call_command("criar_usuario", "c", "Carla", senha="x" * 12)
        u = User.objects.get(username="c")
        self.assertEqual(u.first_name, "Carla")
        self.assertFalse(u.is_superuser)
