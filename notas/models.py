from django.db import models

from core.models import Conteudo


class Nota(Conteudo):
    titulo = models.CharField(max_length=120, blank=True)
    texto = models.TextField()

    class Meta:
        ordering = ["-atualizado_em"]
