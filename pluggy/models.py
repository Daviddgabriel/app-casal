from django.db import models

from core.models import Conteudo, Visibilidade


class ConexaoPluggy(Conteudo):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Ainda não sincronizada"
        OK = "ok", "OK"
        ERRO = "erro", "Com problema"

    item_id = models.CharField(max_length=80, unique=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDENTE)
    erro = models.CharField(max_length=200, blank=True)
    avisos = models.TextField(blank=True)  # um por linha; o usuário dispensa na tela
    ultima_sync = models.DateTimeField(null=True, blank=True)  # última vez que deu certo
    ultima_tentativa = models.DateTimeField(null=True, blank=True)  # segura o agendador de insistir em erro
    consentimento_expira_em = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kw):
        self.visibilidade = Visibilidade.PESSOAL  # dado bancário nunca sai do dono
        super().save(*args, **kw)

    def __str__(self):
        return self.item_id
