from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from core.models import Conteudo
from core.votos import SITUACOES


class Ideia(Conteudo):
    titulo = models.CharField(max_length=200)
    descricao = models.CharField(max_length=300, blank=True)
    custo = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0"))])
    querem = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")
    situacao = models.CharField(max_length=10, choices=SITUACOES, default="ideia")

    class Meta:
        ordering = ["-id"]
