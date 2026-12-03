from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from core.models import Conteudo


class ContaPagar(Conteudo):
    descricao = models.CharField(max_length=140)
    valor = models.DecimalField(max_digits=12, decimal_places=2,
                                validators=[MinValueValidator(Decimal("0.01"), "O valor deve ser maior que zero.")])
    vencimento = models.DateField()
    recorrente_mensal = models.BooleanField(default=False)
    pago_em = models.DateField(null=True, blank=True)
    lancamento = models.ForeignKey("financas.Lancamento", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    aviso_enviado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["vencimento", "id"]
