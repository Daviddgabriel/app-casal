from django.urls import path

from contas_pagar import views

urlpatterns = [
    path("", views.lista, name="contas"),
    path("nova/", views.nova, name="conta_pagar_nova"),
    path("<int:pk>/editar/", views.editar, name="conta_pagar_editar"),
    path("<int:pk>/apagar/", views.apagar, name="conta_pagar_apagar"),
    path("<int:pk>/paguei/", views.paguei, name="conta_pagar_paguei"),
]
