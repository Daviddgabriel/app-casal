from django.conf import settings
from django.db import models

from core.models import Conteudo


class Repeticao(models.TextChoices):
    NENHUMA = "nenhuma", "Não repete"
    DIARIA = "diaria", "Todo dia"
    SEMANAL = "semanal", "Toda semana"
    MENSAL = "mensal", "Todo mês"


class Lembrete(Conteudo):
    titulo = models.CharField(max_length=200)
    quando = models.DateTimeField()
    repeticao = models.CharField(max_length=10, choices=Repeticao.choices, default=Repeticao.NENHUMA)
    precisa_dos_dois = models.BooleanField(default=False)  # só vale para casal/casa
    concluido_em = models.DateTimeField(null=True, blank=True)
    notificado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["quando"]


class ParteConcluida(models.Model):
    lembrete = models.ForeignKey(Lembrete, on_delete=models.CASCADE, related_name="partes")
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["lembrete", "usuario"], name="parte_unica")]
