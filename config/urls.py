from django.contrib.auth.views import LogoutView
from django.urls import include, path

from core.views import Entrar, TrocarSenha, foto_perfil, inicio, perfil, perfil_remover, manifest, push_inscrever, push_remover, sw, tema, tudo

urlpatterns = [
    path("", inicio, name="inicio"),
    path("tudo/", tudo, name="tudo"),
    path("tema/", tema, name="tema"),
    path("entrar/", Entrar.as_view(), name="entrar"),
    path("entrar/foto/<int:pk>/", foto_perfil, name="foto_perfil"),
    path("perfil/", perfil, name="perfil"),
    path("senha/", TrocarSenha.as_view(), name="senha"),
    path("perfil/remover/", perfil_remover, name="perfil_remover"),
    path("sair/", LogoutView.as_view(next_page="/entrar/"), name="sair"),
    path("manifest.json", manifest),
    path("sw.js", sw),
    path("push/inscrever/", push_inscrever),
    path("push/remover/", push_remover),
    path("notas/", include("notas.urls")),
    path("agenda/", include("agenda.urls")),
    path("investimentos/", include("investimentos.urls")),
    path("metas/", include("metas.urls")),
    path("estudos/", include("estudos.urls")),
    path("fitness/", include("fitness.urls")),
    path("desejos/", include("desejos.urls")),
    path("viagens/", include("viagens.urls")),
    path("projetos/", include("projetos.urls")),
    path("futuro/", include("futuro.urls")),
    path("lembretes/", include("lembretes.urls")),
    path("financas/conexoes/", include("pluggy.urls")),
    path("financas/", include("financas.urls")),
    path("contas/", include("contas_pagar.urls")),
]
