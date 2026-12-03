from django.urls import path

from lembretes import views

urlpatterns = [
    path("", views.lista, name="lembretes"),
    path("novo/", views.novo, name="lembrete_novo"),
    path("<int:pk>/editar/", views.editar, name="lembrete_editar"),
    path("<int:pk>/apagar/", views.apagar, name="lembrete_apagar"),
    path("<int:pk>/feito/", views.feito, name="lembrete_feito"),
]
