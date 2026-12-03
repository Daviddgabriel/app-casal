from django.conf import settings

from core.models import Preferencia


def nome_app(request):
    u = getattr(request, "user", None)
    tema = "auto"
    if u is not None and u.is_authenticated:
        tema = Preferencia.objects.filter(usuario=u).values_list("tema", flat=True).first() or "auto"
    return {"NOME_APP": settings.NOME_APP, "tema": tema}
