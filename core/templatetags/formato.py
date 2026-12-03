from decimal import Decimal

from django import template

register = template.Library()
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES_LONGOS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


@register.filter
def brl(v):
    v = Decimal(v)
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"− R$ {s}" if v < 0 else f"R$ {s}"


@register.filter
def data_curta(d):
    """date/datetime -> 'qui 03/12'"""
    return f"{DIAS[d.weekday()][:3]} {d:%d/%m}"


def data_longa(d):
    """'Quinta, 3 de dezembro'"""
    return f"{DIAS[d.weekday()].capitalize()}, {d.day} de {MESES_LONGOS[d.month - 1]}"


@register.filter
def nome_conta(lancamento, usuario):
    """Nome da conta do lançamento só se ela é visível para `usuario`; senão vazio."""
    c = lancamento.conta
    return c.nome if c.dono_id == usuario.pk or c.visibilidade != "pessoal" else ""
