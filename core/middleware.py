from django.shortcuts import redirect
from urllib.parse import urlencode

from core.models import Preferencia

PUBLICOS = ("/entrar/", "/manifest.json", "/sw.js")


class LoginObrigatorioMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        p = request.path
        if not request.user.is_authenticated and p not in PUBLICOS and not p.startswith(("/static/", "/entrar/foto/")):
            return redirect(f"/entrar/?{urlencode({'next': request.get_full_path()}, safe='/')}")
        if (request.user.is_authenticated and p not in ("/senha/", "/sair/") and not p.startswith("/static/")
                and Preferencia.objects.filter(usuario=request.user, trocar_senha=True).exists()):
            return redirect("/senha/")
        return self.get_response(request)
