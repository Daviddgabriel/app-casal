from django.db import models

from core.models import Conteudo


class Projeto(Conteudo):
    SITUACOES = [("ideia", "Ideia"), ("andamento", "Em andamento"), ("pausado", "Pausado"), ("concluido", "Concluído")]
    titulo = models.CharField(max_length=200)
    situacao = models.CharField(max_length=10, choices=SITUACOES, default="ideia")

    def proximo_passo(self):
        return self.etapas.filter(feita=False).first()

    def progresso(self):
        total = self.etapas.count()
        feitas = self.etapas.filter(feita=True).count()
        return feitas, total, round(feitas * 100 / total) if total else 0


class Etapa(models.Model):
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name="etapas")
    texto = models.CharField(max_length=200)
    feita = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]
