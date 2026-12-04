from django.urls import path

from agenda import views

urlpatterns = [
    path("", views.lista, name="agenda"),
    path("google/", views.google, name="agenda_google"),
    path("google/conectar/", views.google_conectar),
    path("google/retorno/", views.google_retorno),
    path("google/desconectar/", views.google_desconectar),
    path("novo/", views.novo, name="compromisso_novo"),
    path("<int:pk>/editar/", views.editar, name="compromisso_editar"),
    path("<int:pk>/apagar/", views.apagar, name="compromisso_apagar"),
]
