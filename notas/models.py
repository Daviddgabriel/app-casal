from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.db import models

from core.models import Conteudo


class Nota(Conteudo):
    titulo = models.CharField(max_length=120, blank=True)
    texto = models.TextField()

    class Meta:
        ordering = ["-atualizado_em"]


class FotoNota(models.Model):
    nota = models.ForeignKey(Nota, on_delete=models.CASCADE, related_name="fotos")
    arquivo = models.ImageField(upload_to="notas/%Y/%m/")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["criado_em"]


@receiver(post_delete, sender=FotoNota)
def _apagar_arquivo(sender, instance, **kw):
    instance.arquivo.delete(save=False)
