from django.contrib.auth.views import LogoutView
from django.urls import include, path

from core.views import Entrar, inicio, manifest, sw, tudo

urlpatterns = [
    path("", inicio, name="inicio"),
    path("tudo/", tudo, name="tudo"),
    path("entrar/", Entrar.as_view(), name="entrar"),
    path("sair/", LogoutView.as_view(next_page="/entrar/"), name="sair"),
    path("manifest.json", manifest),
    path("sw.js", sw),
    path("notas/", include("notas.urls")),
    path("lembretes/", include("lembretes.urls")),
    path("financas/", include("financas.urls")),
    path("contas/", include("contas_pagar.urls")),
]
