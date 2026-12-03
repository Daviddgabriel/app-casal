from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from core.views import inicio

urlpatterns = [
    path("", inicio, name="inicio"),
    path("entrar/", LoginView.as_view(template_name="core/entrar.html"), name="entrar"),
    path("sair/", LogoutView.as_view(next_page="/entrar/"), name="sair"),
]
