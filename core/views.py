from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone

from core.templatetags.formato import data_longa


class Entrar(LoginView):
    template_name = "core/entrar.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["usuarios"] = get_user_model().objects.filter(is_active=True).order_by("id")[:2]
        return ctx


def inicio(request):
    h = timezone.localtime().hour
    saudacao = "Bom dia" if h < 12 else "Boa tarde" if h < 18 else "Boa noite"
    return render(request, "core/inicio.html", {
        "nav": "inicio",
        "saudacao": f"{saudacao}, {request.user.first_name}",
        "hoje": data_longa(timezone.localdate()),
    })


def tudo(request):
    return render(request, "core/tudo.html", {"nav": "tudo"})


def manifest(request):
    return JsonResponse({
        "name": settings.NOME_APP,
        "short_name": settings.NOME_APP,
        "display": "standalone",
        "start_url": "/",
        "background_color": "#F7F6F3",
        "theme_color": "#1C1B22",
    })  # ponytail: sem ícones PNG ainda; o Chrome instala, mas sem ícone próprio


def sw(request):
    with open(settings.BASE_DIR / "core/static/core/sw.js", encoding="utf-8") as f:
        return HttpResponse(f.read(), content_type="application/javascript")
