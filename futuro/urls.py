from django.urls import path

from futuro import views

urlpatterns = [
    path("", views.lista, name="futuro"),
    path("novo/", views.novo, name="plano_novo"),
    path("<int:pk>/editar/", views.editar, name="plano_editar"),
    path("<int:pk>/apagar/", views.apagar, name="plano_apagar"),
]
