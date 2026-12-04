from django.conf import settings
from django.db import models

from core.models import Conteudo


class Investimento(Conteudo):
    class Tipo(models.TextChoices):
        RENDA_FIXA = "renda_fixa", "renda fixa"
        RENDA_VARIAVEL = "renda_variavel", "renda variável"
        RESERVA = "reserva", "reserva"
        OUTRO = "outro", "outro"

    nome = models.CharField(max_length=120)
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.RENDA_FIXA)
    valor_atual = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ["nome"]


class Movimento(models.Model):
    """valor positivo = aporte, negativo = resgate."""
    investimento = models.ForeignKey(Investimento, on_delete=models.CASCADE, related_name="movimentos")
    data = models.DateField()
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")

    class Meta:
        ordering = ["-data", "-id"]
