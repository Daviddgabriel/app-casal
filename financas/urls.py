from django.urls import path

from financas import views

urlpatterns = [
    path("", views.inicio, name="financas"),
    path("contas/nova/", views.conta_nova, name="conta_nova"),
    path("contas/<int:pk>/", views.conta, name="conta"),
    path("contas/<int:pk>/fatura/", views.fatura, name="fatura"),
    path("contas/<int:pk>/apagar/", views.conta_apagar, name="conta_apagar"),
    path("acertar/", views.acertar, name="acertar"),
    path("lancar/", views.lancar, name="lancar"),
    path("lancamentos/<int:pk>/editar/", views.lancamento_editar, name="lancamento_editar"),
    path("lancamentos/<int:pk>/apagar/", views.lancamento_apagar, name="lancamento_apagar"),
]
