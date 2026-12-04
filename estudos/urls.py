from django.urls import path

from estudos import views

urlpatterns = [
    path("", views.lista, name="estudos"),
    path("novo/", views.novo, name="estudo_novo"),
    path("<int:pk>/editar/", views.editar, name="estudo_editar"),
    path("<int:pk>/apagar/", views.apagar, name="estudo_apagar"),
    path("<int:pk>/sessao/", views.sessao, name="estudo_sessao"),
    path("<int:pk>/progresso/", views.progresso, name="estudo_progresso"),
    path("sessao/<int:pk>/apagar/", views.sessao_apagar, name="sessao_apagar"),
]
