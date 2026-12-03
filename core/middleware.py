from django.shortcuts import redirect
from urllib.parse import urlencode

PUBLICOS = ("/entrar/", "/manifest.json", "/sw.js")


class LoginObrigatorioMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        p = request.path
        if not request.user.is_authenticated and p not in PUBLICOS and not p.startswith(("/static/", "/entrar/foto/")):
            return redirect(f"/entrar/?{urlencode({'next': request.get_full_path()}, safe='/')}")
        return self.get_response(request)
