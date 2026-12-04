from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.models import Conteudo


class Treino(Conteudo):
    data = models.DateField()
    descricao = models.CharField(max_length=200)
    km = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0"))])
    feito = models.BooleanField(default=False)


class Pesagem(models.Model):
    """Não é Conteudo: só o próprio usuário vê e apaga."""
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    data = models.DateField()
    kg = models.DecimalField(max_digits=5, decimal_places=1, validators=[MinValueValidator(Decimal("20")), MaxValueValidator(Decimal("400"))])

    class Meta:
        ordering = ["-data", "-id"]
