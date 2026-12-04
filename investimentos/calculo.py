from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core.acesso import visiveis
from investimentos.models import Investimento, Movimento


def do_aba(usuario, aba):
    qs = visiveis(Investimento.objects.all(), usuario)
    if aba == "casal":
        return qs.exclude(visibilidade="pessoal")
    return qs.filter(dono=usuario, visibilidade="pessoal")


def resumo(usuario, aba):
    invs = list(do_aba(usuario, aba).order_by("-valor_atual", "nome"))
    maior = max((i.valor_atual for i in invs), default=0)
    itens = [(i, int(i.valor_atual / maior * 100) if maior > 0 else 0) for i in invs]
    hoje = timezone.localdate()
    movs = Movimento.objects.filter(investimento__in=invs)
    aportado = movs.filter(valor__gt=0, data__year=hoje.year, data__month=hoje.month).aggregate(s=Sum("valor"))["s"]
    return {"total": sum((i.valor_atual for i in invs), Decimal("0")), "aportado_mes": aportado or Decimal("0"),
            "itens": itens, "ultimos": list(movs.filter(valor__gt=0).select_related("investimento", "autor")[:5])}


def movimentar(inv, usuario, valor, data):
    """valor > 0 aporte, < 0 resgate. Recusa zero e resgate maior que o valor atual."""
    if valor == 0:
        raise ValidationError("Informe um valor maior que zero.")
    with transaction.atomic():
        inv = Investimento.objects.select_for_update().get(pk=inv.pk)
        if inv.valor_atual + valor < 0:
            raise ValidationError("O resgate é maior que o valor atual do investimento.")
        inv.valor_atual += valor
        inv.save(update_fields=["valor_atual", "atualizado_em"])
        return Movimento.objects.create(investimento=inv, autor=usuario, valor=valor, data=data)
