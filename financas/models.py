from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from core.models import Conteudo


class Conta(Conteudo):
    class Tipo(models.TextChoices):
        CORRENTE = "corrente", "Conta corrente"
        CARTEIRA = "carteira", "Carteira"
        CARTAO = "cartao", "Cartão de crédito"
        INVESTIMENTO = "investimento", "Investimento"

    nome = models.CharField(max_length=80)
    tipo = models.CharField(max_length=15, choices=Tipo.choices, default=Tipo.CORRENTE)
    saldo_inicial = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    dia_fechamento = models.PositiveSmallIntegerField(null=True, blank=True)
    dia_vencimento = models.PositiveSmallIntegerField(null=True, blank=True)
    pluggy_id = models.CharField(max_length=80, null=True, blank=True, unique=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Categoria(models.Model):
    nome = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Lancamento(models.Model):
    class Tipo(models.TextChoices):
        ENTRADA = "entrada", "Entrada"
        SAIDA = "saida", "Saída"
        TRANSFERENCIA = "transferencia", "Transferência"

    # PROTECT: apagar conta nunca leva o histórico de dinheiro junto
    conta = models.ForeignKey(Conta, on_delete=models.PROTECT, related_name="lancamentos")
    tipo = models.CharField(max_length=15, choices=Tipo.choices)
    valor = models.DecimalField(max_digits=12, decimal_places=2,
                                validators=[MinValueValidator(Decimal("0.01"), "O valor deve ser maior que zero.")])
    data = models.DateField(default=timezone.localdate)
    categoria = models.ForeignKey(Categoria, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    descricao = models.CharField(max_length=140, blank=True)
    conta_destino = models.ForeignKey(Conta, null=True, blank=True, on_delete=models.PROTECT, related_name="entradas_transferidas")
    pluggy_id = models.CharField(max_length=80, null=True, blank=True, unique=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data", "-id"]
