import calendar
from datetime import timedelta

from django.db import transaction
from django.http import Http404

from contas_pagar.models import ContaPagar
from core.acesso import visiveis
from financas.models import Conta, Lancamento


def _mes_seguinte(d):
    mes = d.month % 12 + 1
    ano = d.year + (d.month == 12)
    return d.replace(year=ano, month=mes, day=min(d.day, calendar.monthrange(ano, mes)[1]))


def pagar(cp, usuario, conta, data):
    """Marca como paga (e lança a saída em `conta`, se dada). Devolve a conta do mês seguinte se recorrente."""
    if conta is not None and not visiveis(Conta.objects.filter(pk=conta.pk), usuario).exists():
        raise Http404
    with transaction.atomic():
        # relê travando a linha: dois "Paguei" ao mesmo tempo não lançam duas saídas
        cp = ContaPagar.objects.select_for_update().get(pk=cp.pk)
        if cp.pago_em:
            return None
        if conta is not None:
            cp.lancamento = Lancamento.objects.create(
                conta=conta, tipo=Lancamento.Tipo.SAIDA, valor=cp.valor, data=data,
                descricao=cp.descricao, categoria=None, criado_por=usuario)
        cp.pago_em = data
        cp.save()
        if not cp.recorrente_mensal:
            return None
        return ContaPagar.objects.create(
            dono=cp.dono, visibilidade=cp.visibilidade, descricao=cp.descricao, valor=cp.valor,
            recorrente_mensal=True, vencimento=_mes_seguinte(cp.vencimento))


def vencendo(usuario, hoje):
    return visiveis(ContaPagar.objects.filter(pago_em__isnull=True, vencimento__lte=hoje + timedelta(days=3)), usuario)
