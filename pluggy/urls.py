from django.urls import path

from pluggy import views

urlpatterns = [
    path("", views.lista, name="conexoes"),
    path("<int:pk>/atualizar/", views.atualizar, name="conexao_atualizar"),
    path("<int:pk>/remover/", views.remover, name="conexao_remover"),
    path("<int:pk>/dispensar-avisos/", views.dispensar_avisos, name="conexao_dispensar_avisos"),
]
