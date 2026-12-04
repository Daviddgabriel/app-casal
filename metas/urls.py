from django.urls import path

from metas import views

urlpatterns = [
    path("", views.lista, name="metas"),
    path("nova/", views.nova, name="meta_nova"),
    path("<int:pk>/editar/", views.editar, name="meta_editar"),
    path("<int:pk>/apagar/", views.apagar, name="meta_apagar"),
    path("<int:pk>/progresso/", views.progresso, name="meta_progresso"),
    path("<int:pk>/concluir/", views.concluir, name="meta_concluir"),
    path("<int:pk>/reabrir/", views.reabrir, name="meta_reabrir"),
]
