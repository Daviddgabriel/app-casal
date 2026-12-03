import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from django import forms

from core.forms import VisibilidadeMixin

from notas.models import Nota


class NotaForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Nota
        fields = ["titulo", "texto", "visibilidade"]
        widgets = {"texto": forms.Textarea(attrs={"rows": 5, "class": "in"}),
                   "titulo": forms.TextInput(attrs={"class": "in"})}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        # só o dono muda a visibilidade: para os outros o campo some e o valor postado é ignorado
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False  # omitido => mantém o padrão do modelo (pessoal)


MAX_FOTOS = 10
MAX_BYTES = 25 * 1024 * 1024


def preparar_foto(arq):
    """Valida, endireita, reduz para no máximo 2000 px e regrava em JPEG (sem EXIF, ou seja, sem GPS)."""
    if arq.size > MAX_BYTES:
        raise forms.ValidationError(f"“{arq.name}” passa de 25 MB.")
    try:
        img = Image.open(arq)
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB")
    except Exception:  # Pillow levanta vários tipos para arquivo que não é imagem
        raise forms.ValidationError(f"“{arq.name}” não é uma foto que o app consiga abrir (use JPG, PNG ou WebP).")
    img.thumbnail((2000, 2000))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return ContentFile(buf.getvalue(), name=f"{uuid.uuid4().hex}.jpg")


def fotos_do_post(request):
    arquivos = request.FILES.getlist("fotos")
    if len(arquivos) > MAX_FOTOS:
        raise forms.ValidationError(f"Envie no máximo {MAX_FOTOS} fotos por vez.")
    return [preparar_foto(a) for a in arquivos]
