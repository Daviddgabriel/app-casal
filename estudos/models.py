from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.models import Conteudo


class Estudo(Conteudo):
    titulo = models.CharField(max_length=200)
    alvo = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    unidade = models.CharField(max_length=20, blank=True)
    atual = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    proximo = models.CharField(max_length=200, blank=True)

    @property
    def em_horas(self):
        """Unidade "h": o progresso vem das sessões, não do "+ / definir"."""
        return self.unidade.strip().lower() == "h"

    def feito(self) -> Decimal:
        if self.em_horas:
            minutos = self.sessoes.aggregate(t=models.Sum("minutos"))["t"] or 0
            return (Decimal(minutos) / 60).quantize(Decimal("0.1"))
        return self.atual

    def progresso(self):
        if not self.alvo:
            return None
        return max(0, min(100, round(self.feito() * 100 / self.alvo)))


class Sessao(models.Model):
    estudo = models.ForeignKey(Estudo, on_delete=models.CASCADE, related_name="sessoes")
    data = models.DateField()
    minutos = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1440)])
