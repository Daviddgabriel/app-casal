from django import template
from django.contrib.auth import get_user_model

from core.models import Preferencia

register = template.Library()


@register.inclusion_tag("core/_avatar.html")
def avatar(usuario, tam=36):
    p = Preferencia.objects.filter(usuario=usuario).only("foto").first()
    primeiro = get_user_model().objects.filter(is_active=True).order_by("id").values_list("id", flat=True).first()
    return {"u": usuario, "tam": tam, "fonte": round(tam * 0.42), "cor": "d" if usuario.pk == primeiro else "e",
            "foto": p.foto.name.rsplit("/", 1)[-1] if p and p.foto else ""}
