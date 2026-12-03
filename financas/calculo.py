from decimal import Decimal

from django.db.models import Q, Sum

from core.acesso import visiveis
from financas.models import Conta, Lancamento


def lancamentos_visiveis(usuario):
    # Task 9 soma aqui os lançamentos com divisão
    return Lancamento.objects.filter(conta__in=visiveis(Conta.objects.all(), usuario))


def saldo_conta(conta, ate=None):
    qs = Lancamento.objects.filter(Q(conta=conta) | Q(conta_destino=conta))
    if ate:
        qs = qs.filter(data__lte=ate)
    T = Lancamento.Tipo
    r = qs.aggregate(
        ent=Sum("valor", filter=Q(conta=conta, tipo=T.ENTRADA)),
        sai=Sum("valor", filter=Q(conta=conta, tipo=T.SAIDA)),
        tsai=Sum("valor", filter=Q(conta=conta, tipo=T.TRANSFERENCIA)),
        tent=Sum("valor", filter=Q(conta_destino=conta, tipo=T.TRANSFERENCIA)),
    )
    z = Decimal("0")
    return Decimal(conta.saldo_inicial) + (r["ent"] or z) - (r["sai"] or z) - (r["tsai"] or z) + (r["tent"] or z)
