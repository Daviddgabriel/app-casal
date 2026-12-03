from django.contrib.auth.views import LoginView
from django.urls import path

urlpatterns = [
    path("entrar/", LoginView.as_view(template_name="core/entrar.html"), name="entrar"),
]
