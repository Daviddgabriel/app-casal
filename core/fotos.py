import io
import uuid

from django import forms
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_BYTES = 25 * 1024 * 1024


def preparar_foto(arq, lado=2000, quadrada=False):
    """Valida, endireita, reduz (ou recorta quadrada) e regrava em JPEG sem EXIF, ou seja, sem GPS."""
    if arq.size > MAX_BYTES:
        raise forms.ValidationError(f"“{arq.name}” passa de 25 MB.")
    try:
        img = ImageOps.exif_transpose(Image.open(arq)).convert("RGB")
    except Exception:  # Pillow levanta vários tipos para arquivo que não é imagem
        raise forms.ValidationError(f"“{arq.name}” não é uma foto que o app consiga abrir (use JPG, PNG ou WebP).")
    if quadrada:
        img = ImageOps.fit(img, (lado, lado))
    else:
        img.thumbnail((lado, lado))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return ContentFile(buf.getvalue(), name=f"{uuid.uuid4().hex}.jpg")
