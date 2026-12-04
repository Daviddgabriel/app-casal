from django.urls import path

from fitness import views

urlpatterns = [
    path("", views.lista, name="fitness"),
    path("novo/", views.novo, name="treino_novo"),
    path("repetir/", views.repetir, name="treino_repetir"),
    path("peso/", views.peso, name="peso"),
    path("peso/<int:pk>/apagar/", views.peso_apagar, name="peso_apagar"),
    path("<int:pk>/editar/", views.editar, name="treino_editar"),
    path("<int:pk>/apagar/", views.apagar, name="treino_apagar"),
    path("<int:pk>/feito/", views.feito, name="treino_feito"),
]
