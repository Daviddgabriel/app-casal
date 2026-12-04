from django.urls import path

from investimentos import views

urlpatterns = [
    path("", views.lista, name="investimentos"),
    path("novo/", views.novo, name="investimento_novo"),
    path("<int:pk>/editar/", views.editar, name="investimento_editar"),
    path("<int:pk>/apagar/", views.apagar, name="investimento_apagar"),
    path("<int:pk>/movimento/", views.movimento, name="investimento_movimento"),
    path("<int:pk>/atualizar/", views.atualizar, name="investimento_atualizar"),
]
