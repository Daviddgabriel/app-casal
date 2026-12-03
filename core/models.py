from django.conf import settings
from django.db import models


class Visibilidade(models.TextChoices):
    PESSOAL = "pessoal", "Pessoal"
    CASAL = "casal", "Casal"
    CASA = "casa", "Casa"


class Conteudo(models.Model):
    dono = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    visibilidade = models.CharField(max_length=10, choices=Visibilidade.choices, default=Visibilidade.PESSOAL)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class InscricaoPush(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    endpoint = models.TextField(unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)


class Preferencia(models.Model):
    TEMAS = [("auto", "Automático"), ("claro", "Claro"), ("escuro", "Escuro")]
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferencia")
    tema = models.CharField(max_length=10, choices=TEMAS, default="auto")
    foto = models.ImageField(upload_to="perfil/", blank=True)
    trocar_senha = models.BooleanField(default=False)  # senha provisória: pede troca no próximo acesso
