from django.urls import path

from desejos import views

urlpatterns = [
    path("", views.lista, name="desejos"),
    path("novo/", views.novo, name="ideia_nova"),
    path("<int:pk>/editar/", views.editar, name="ideia_editar"),
    path("<int:pk>/apagar/", views.apagar, name="ideia_apagar"),
    path("<int:pk>/quero/", views.quero, name="ideia_quero"),
    path("<int:pk>/situacao/", views.situacao, name="ideia_situacao"),
]
