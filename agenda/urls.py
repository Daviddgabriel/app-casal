from django.urls import path

from agenda import views

urlpatterns = [
    path("", views.lista, name="agenda"),
    path("novo/", views.novo, name="compromisso_novo"),
    path("<int:pk>/editar/", views.editar, name="compromisso_editar"),
    path("<int:pk>/apagar/", views.apagar, name="compromisso_apagar"),
]
