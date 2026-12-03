import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from core.models import Preferencia

_MEDIA = tempfile.mkdtemp()


def _jpeg(tam=(1200, 800)):
    b = io.BytesIO()
    Image.new("RGB", tam, "blue").save(b, "JPEG")
    return SimpleUploadedFile("eu.jpg", b.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=_MEDIA)
class FotoPerfil(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user("a", password="x" * 12, first_name="Ana")
        self.b = U.objects.create_user("b", password="x" * 12, first_name="Bia")
        self.client.force_login(self.a)

    def test_envia_recorta_quadrada_e_aparece_no_inicio_e_no_login(self):
        self.assertRedirects(self.client.post("/perfil/", {"foto": _jpeg()}), "/")
        pref = Preferencia.objects.get(usuario=self.a)
        self.assertEqual(Image.open(pref.foto.path).size, (400, 400))
        self.assertContains(self.client.get("/"), f"/entrar/foto/{self.a.pk}/")
        self.client.logout()
        r = self.client.get("/entrar/")
        self.assertContains(r, f"/entrar/foto/{self.a.pk}/")
        self.assertContains(r, ">B</span>")  # quem não tem foto continua com a inicial
        self.assertEqual(self.client.get(f"/entrar/foto/{self.a.pk}/")["Content-Type"], "image/jpeg")

    def test_trocar_apaga_a_antiga_e_remover_volta_a_inicial(self):
        self.client.post("/perfil/", {"foto": _jpeg()})
        antiga = Preferencia.objects.get(usuario=self.a).foto.path
        self.client.post("/perfil/", {"foto": _jpeg()})
        import os
        self.assertFalse(os.path.exists(antiga))
        self.client.post("/perfil/remover/")
        self.assertFalse(Preferencia.objects.get(usuario=self.a).foto)
        self.assertContains(self.client.get("/"), ">A</span>")

    def test_arquivo_invalido_mostra_erro(self):
        r = self.client.post("/perfil/", {"foto": SimpleUploadedFile("x.jpg", b"nada")})
        self.assertContains(r, "não é uma foto")

    def test_sem_foto_404_e_rota_publica_nao_abre_mais_nada(self):
        self.client.logout()
        self.assertEqual(self.client.get(f"/entrar/foto/{self.b.pk}/").status_code, 404)
        self.assertEqual(self.client.get("/perfil/").status_code, 302)
