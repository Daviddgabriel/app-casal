from django.conf import settings
from django.db import models


class Visibilidade(models.TextChoices):
    PESSOAL = "pessoal", "Pessoal"
    CASAL = "casal", "Casal"
    CASA = "casa", "Casa"


class Conteudo(models.Model):
    dono = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    visibilidade = models.CharField(max_length=10, choices=Visibilidade.choices, default=Visibilidade.PESSOAL)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
