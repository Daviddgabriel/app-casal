from decimal import Decimal

from django.db import models

from core.acesso import visiveis
from core.models import Conteudo, Visibilidade
from investimentos.models import Investimento


def investimentos_elegiveis(visibilidade, dono):
    """Investimentos que uma meta com essa visibilidade e esse dono pode ligar/mostrar:
    pessoal -> os visíveis ao dono; casal/casa -> só os de casal/casa (nunca os pessoais de ninguém)."""
    if visibilidade == Visibilidade.PESSOAL:
        return visiveis(Investimento.objects.all(), dono)
    return Investimento.objects.filter(visibilidade__in=[Visibilidade.CASAL, Visibilidade.CASA])


class Meta(Conteudo):
    titulo = models.CharField(max_length=200)
    alvo = models.DecimalField(max_digits=12, decimal_places=2)
    unidade = models.CharField(max_length=20, blank=True)
    atual = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    prazo = models.DateField(null=True, blank=True)
    concluida_em = models.DateTimeField(null=True, blank=True)
    investimentos = models.ManyToManyField(Investimento, blank=True, related_name="+")

    def ligados(self):
        """Investimentos ligados que continuam elegíveis (checado na leitura, não só ao salvar)."""
        return self.investimentos.filter(pk__in=investimentos_elegiveis(self.visibilidade, self.dono))

    def atual_efetivo(self) -> Decimal:
        if not self.investimentos.exists():
            return self.atual
        return sum((i.valor_atual for i in self.ligados()), Decimal("0"))

    def progresso(self) -> int:
        return max(0, min(100, round(self.atual_efetivo() * 100 / self.alvo)))
