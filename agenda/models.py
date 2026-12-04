from datetime import timedelta

from django.conf import settings
from django.db import models

from agenda.regras import inicio
from core.models import Conteudo


class Compromisso(Conteudo):
    QUEM_VAI = [("dono", "Só quem criou"), ("outro", "Só a outra pessoa"), ("ambos", "Os dois")]
    AVISOS = [(None, "Sem aviso"), (0, "Na hora"), (15, "15 min antes"), (60, "1 hora antes"), (1440, "1 dia antes")]

    titulo = models.CharField(max_length=200)
    data = models.DateField()
    hora = models.TimeField(null=True, blank=True)  # vazio = dia inteiro
    local = models.CharField(max_length=200, blank=True)
    quem_vai = models.CharField(max_length=5, choices=QUEM_VAI, default="ambos")  # ignorado quando pessoal
    aviso_min = models.IntegerField(null=True, blank=True, choices=AVISOS)
    aviso_em = models.DateTimeField(null=True, blank=True)
    avisado_em = models.DateTimeField(null=True, blank=True)
    google_pendente = models.BooleanField(default=True)  # usado pela sincronização com o Google

    class Meta:
        ordering = ["data", "hora"]

    def save(self, *args, **kw):
        novo = None if self.aviso_min is None else inicio(self) - timedelta(minutes=self.aviso_min)
        antigo = Compromisso.objects.filter(pk=self.pk).values_list("aviso_em", flat=True).first() if self.pk else None
        if novo != antigo:
            self.avisado_em = None  # mudou quando avisar: rearma
        self.aviso_em = novo
        self.google_pendente = True  # qualquer edição precisa refletir no Google
        super().save(*args, **kw)


class ContaGoogle(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    refresh_token = models.TextField()  # texto puro: o servidor é o PC do dono
    agenda_id = models.CharField(max_length=300, blank=True)
    erro = models.CharField(max_length=200, blank=True)  # preenchido quando o Google recusa: mostra "reconectar"


class EventoGoogle(models.Model):
    compromisso = models.ForeignKey(Compromisso, null=True, on_delete=models.SET_NULL)  # nulo = apagado, falta apagar no Google
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    google_id = models.CharField(max_length=300)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["compromisso", "usuario"], name="evento_google_unico")]
