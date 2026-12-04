from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from core.models import Conteudo
from core.votos import SITUACOES
from metas.models import Meta


class Viagem(Conteudo):
    titulo = models.CharField(max_length=200)
    descricao = models.CharField(max_length=200, blank=True)
    dias = models.PositiveSmallIntegerField(null=True, blank=True)
    epoca = models.CharField(max_length=60, blank=True)
    custo = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0"))])
    meta = models.ForeignKey(Meta, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    querem = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")
    situacao = models.CharField(max_length=10, choices=SITUACOES, default="ideia")

    class Meta:
        ordering = ["-id"]

    def meta_visivel(self):
        """A meta ligada só conta enquanto não for pessoal (checado na leitura)."""
        return self.meta if self.meta and self.meta.visibilidade != "pessoal" else None

    def guardado(self):
        m = self.meta_visivel()
        return m.atual_efetivo() if m else None


class Ponto(models.Model):
    viagem = models.ForeignKey(Viagem, on_delete=models.CASCADE, related_name="pontos")
    texto = models.CharField(max_length=200)
    pro = models.BooleanField()
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")

    class Meta:
        ordering = ["id"]
