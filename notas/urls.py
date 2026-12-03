from django.urls import path

from notas import views

urlpatterns = [
    path("", views.lista, name="notas"),
    path("nova/", views.nova, name="nota_nova"),
    path("<int:pk>/editar/", views.editar, name="nota_editar"),
    path("<int:pk>/apagar/", views.apagar, name="nota_apagar"),
]
