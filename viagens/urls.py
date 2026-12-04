from django.urls import path

from viagens import views

urlpatterns = [
    path("", views.lista, name="viagens"),
    path("novo/", views.novo, name="viagem_nova"),
    path("<int:pk>/", views.detalhe, name="viagem"),
    path("<int:pk>/editar/", views.editar, name="viagem_editar"),
    path("<int:pk>/apagar/", views.apagar, name="viagem_apagar"),
    path("<int:pk>/quero/", views.quero, name="viagem_quero"),
    path("<int:pk>/situacao/", views.situacao, name="viagem_situacao"),
    path("<int:pk>/ponto/", views.ponto, name="viagem_ponto"),
    path("ponto/<int:pk>/apagar/", views.ponto_apagar, name="viagem_ponto_apagar"),
]
