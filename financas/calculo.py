from calendar import monthrange
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal

from django.db.models import Q, Sum

from core.acesso import visiveis
from core.usuarios import outro
from financas.models import Acerto, Conta, Divisao, Lancamento


def lancamentos_visiveis(usuario):
    """Os de conta visível, os que entram numa conta visível e os divididos (sem direito a editar: ver _do_usuario)."""
    contas = visiveis(Conta.objects.all(), usuario)
    return Lancamento.objects.filter(
        Q(conta__in=contas) | Q(conta_destino__in=contas) | Q(divisao__isnull=False)).distinct()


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


def _dia(ano, mes, dia):
    return date(ano, mes, min(dia, monthrange(ano, mes)[1]))


def _mes_anterior(ano, mes):
    return (ano - 1, 12) if mes == 1 else (ano, mes - 1)


def periodo_fatura(conta, ano, mes):
    fim = _dia(ano, mes, conta.dia_fechamento)
    return _dia(*_mes_anterior(ano, mes), conta.dia_fechamento) + timedelta(days=1), fim


def vencimento_fatura(conta, ano, mes):
    if conta.dia_vencimento <= conta.dia_fechamento:
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
    return _dia(ano, mes, conta.dia_vencimento)


def fatura_atual(conta, hoje):
    """(ano, mes) da fatura cujo período contém `hoje`."""
    if hoje <= periodo_fatura(conta, hoje.year, hoje.month)[1]:
        return hoje.year, hoje.month
    return (hoje.year + 1, 1) if hoje.month == 12 else (hoje.year, hoje.month + 1)


def total_fatura(conta, ano, mes):
    """Saídas menos entradas (estornos) no cartão; pagamentos (transferências) não entram."""
    ini, fim = periodo_fatura(conta, ano, mes)
    T = Lancamento.Tipo
    r = Lancamento.objects.filter(conta=conta, data__range=(ini, fim)).aggregate(
        sai=Sum("valor", filter=Q(tipo=T.SAIDA)), ent=Sum("valor", filter=Q(tipo=T.ENTRADA)))
    return (r["sai"] or Decimal("0")) - (r["ent"] or Decimal("0"))


def dividir(lancamento, parte_outro=None, area="casal"):
    if lancamento.tipo != Lancamento.Tipo.SAIDA:
        raise ValueError("Só saída pode ser dividida.")
    if parte_outro is None:  # metade para baixo: o centavo extra fica com quem pagou
        parte_outro = (lancamento.valor / 2).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    if not 0 < parte_outro <= lancamento.valor:
        raise ValueError("A parte do outro deve ficar entre R$ 0,01 e o valor total.")
    return Divisao.objects.update_or_create(
        lancamento=lancamento, defaults={"parte_outro": parte_outro, "area": area})[0]


def saldo_acerto(usuario):
    """Positivo = o outro deve ao usuário."""
    o = outro(usuario)
    soma = lambda qs, campo: qs.aggregate(t=Sum(campo))["t"] or Decimal("0")
    pagou = lambda u: soma(Divisao.objects.filter(lancamento__conta__dono=u), "parte_outro")
    acertos = lambda de, para: soma(Acerto.objects.filter(de=de, para=para), "valor")
    return pagou(usuario) - pagou(o) - acertos(o, usuario) + acertos(usuario, o)
