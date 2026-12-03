from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from notas.models import Nota


class NotaPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/notas/"

    def criar(self, dono, visibilidade):
        return Nota.objects.create(dono=dono, visibilidade=visibilidade, texto=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("get", f"/notas/{obj.pk}/editar/"), ("post", f"/notas/{obj.pk}/editar/"),
                ("post", f"/notas/{obj.pk}/apagar/")]

    def texto(self, obj):
        return obj.texto

    def url_apagar(self, obj):
        return f"/notas/{obj.pk}/apagar/"

    def test_aba_casa_mostra_so_casa(self):
        self.criar(self.a, "casal")
        self.criar(self.a, "casa")
        self.client.force_login(self.b)
        r = self.client.get("/notas/?aba=casa")
        self.assertContains(r, "segredo-casa")
        self.assertNotContains(r, "segredo-casal")

    def test_aba_minhas_so_pessoal_do_proprio(self):
        self.criar(self.a, "pessoal")
        self.criar(self.a, "casal")
        self.criar(self.b, "pessoal")
        self.client.force_login(self.a)
        r = self.client.get("/notas/?aba=minhas")
        self.assertContains(r, "segredo-pessoal")
        self.assertNotContains(r, "segredo-casal")

    def test_busca_combina_com_aba(self):
        Nota.objects.create(dono=self.a, visibilidade="casa", titulo="Wi-Fi", texto="abc")
        Nota.objects.create(dono=self.a, visibilidade="casa", texto="outra")
        Nota.objects.create(dono=self.a, visibilidade="casal", texto="abc casal")
        self.client.force_login(self.a)
        r = self.client.get("/notas/?aba=casa&q=wi-fi")
        self.assertContains(r, "abc")
        self.assertNotContains(r, "outra")
        self.assertNotContains(r, "abc casal")

    def test_vazio(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/notas/"), "Nenhuma anotação ainda.")

    def test_criar_redireciona_e_dono_e_pessoal_por_padrao(self):
        self.client.force_login(self.a)
        r = self.client.post("/notas/nova/", {"texto": "oi"})
        self.assertRedirects(r, "/notas/")
        n = Nota.objects.get()
        self.assertEqual((n.dono, n.visibilidade), (self.a, "pessoal"))

    def test_apagar_get_405_e_dono_apaga(self):
        n = self.criar(self.a, "casal")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.url_apagar(n)).status_code, 405)
        self.assertRedirects(self.client.post(self.url_apagar(n)), "/notas/")
        self.assertFalse(Nota.objects.exists())

    def test_b_edita_texto_de_nota_casal_mas_nao_muda_visibilidade(self):
        n = Nota.objects.create(dono=self.a, visibilidade="casal", texto="x")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(f"/notas/{n.id}/editar/"), 'name="visibilidade"')
        self.client.post(f"/notas/{n.id}/editar/", {"texto": "y", "visibilidade": "pessoal"})
        n.refresh_from_db()
        self.assertEqual((n.texto, n.visibilidade), ("y", "casal"))

    def test_dono_muda_visibilidade(self):
        n = Nota.objects.create(dono=self.a, visibilidade="casal", texto="x")
        self.client.force_login(self.a)
        self.client.post(f"/notas/{n.id}/editar/", {"texto": "x", "visibilidade": "casa"})
        n.refresh_from_db()
        self.assertEqual(n.visibilidade, "casa")


import io
import os
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from notas.models import FotoNota

_MEDIA = tempfile.mkdtemp()


def _jpeg(tamanho=(3000, 1000), exif_gps=False):
    buf = io.BytesIO()
    img = Image.new("RGB", tamanho, "red")
    kw = {}
    if exif_gps:
        ex = Image.Exif()
        ex[0x8825] = {1: "S", 2: (1.0, 2.0, 3.0)}  # GPSInfo
        kw["exif"] = ex
    img.save(buf, "JPEG", **kw)
    return SimpleUploadedFile("f.jpg", buf.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=_MEDIA)
class NotaFotos(PrivacidadeMixin, TestCase):
    url_lista = "/notas/"

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    def criar(self, dono, visibilidade):
        n = Nota.objects.create(dono=dono, visibilidade=visibilidade, texto=f"segredo-{visibilidade}")
        FotoNota.objects.create(nota=n, arquivo=SimpleUploadedFile("x.jpg", _jpeg().read()))
        return n

    def urls_do_objeto(self, obj):
        f = obj.fotos.get()
        return [("get", f"/notas/foto/{f.pk}/"), ("post", f"/notas/foto/{f.pk}/apagar/")]

    def texto(self, obj):
        return obj.texto

    def url_apagar(self, obj):
        return f"/notas/{obj.pk}/apagar/"

    def test_envio_reduz_regrava_jpeg_sem_exif(self):
        self.client.force_login(self.a)
        r = self.client.post("/notas/nova/", {"texto": "com foto", "fotos": [_jpeg(exif_gps=True), _jpeg((50, 50))]})
        self.assertRedirects(r, "/notas/")
        fotos = Nota.objects.get().fotos.all()
        self.assertEqual(len(fotos), 2)
        img = Image.open(fotos[0].arquivo.path)
        self.assertEqual((img.format, max(img.size)), ("JPEG", 2000))
        self.assertNotIn(0x8825, img.getexif())

    def test_arquivo_que_nao_e_imagem_nao_salva_nada(self):
        self.client.force_login(self.a)
        falso = SimpleUploadedFile("x.jpg", b"<html>oi</html>", content_type="image/jpeg")
        r = self.client.post("/notas/nova/", {"texto": "x", "fotos": [falso]})
        self.assertContains(r, "não é uma foto")
        self.assertFalse(Nota.objects.exists())

    def test_b_ve_e_remove_foto_de_nota_casal(self):
        n = self.criar(self.a, "casal")
        f = n.fotos.get()
        self.client.force_login(self.b)
        r = self.client.get(f"/notas/foto/{f.pk}/")
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "image/jpeg"))
        self.assertRedirects(self.client.post(f"/notas/foto/{f.pk}/apagar/"), f"/notas/{n.pk}/editar/")
        self.assertFalse(FotoNota.objects.exists())

    def test_apagar_nota_apaga_arquivo(self):
        n = self.criar(self.a, "pessoal")
        caminho = n.fotos.get().arquivo.path
        self.client.force_login(self.a)
        self.client.post(f"/notas/{n.pk}/apagar/")
        self.assertFalse(os.path.exists(caminho))

    def test_sem_login_nao_abre_foto(self):
        f = self.criar(self.a, "casa").fotos.get()
        self.assertNotEqual(self.client.get(f"/notas/foto/{f.pk}/").status_code, 200)
