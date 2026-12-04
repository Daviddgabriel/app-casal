from django.urls import path

from projetos import views

urlpatterns = [
    path("", views.lista, name="projetos"),
    path("novo/", views.novo, name="projeto_novo"),
    path("<int:pk>/", views.detalhe, name="projeto"),
    path("<int:pk>/editar/", views.editar, name="projeto_editar"),
    path("<int:pk>/apagar/", views.apagar, name="projeto_apagar"),
    path("<int:pk>/etapas/", views.etapa_nova, name="etapa_nova"),
    path("etapa/<int:pk>/alternar/", views.etapa_alternar, name="etapa_alternar"),
    path("etapa/<int:pk>/apagar/", views.etapa_apagar, name="etapa_apagar"),
]
