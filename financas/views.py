from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.db.models import ProtectedError
from django.http import Http404
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.templatetags.formato import MESES_LONGOS
from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.usuarios import outro
from financas.calculo import (fatura_atual, saldo_acerto, lancamentos_visiveis, periodo_fatura, resumo_mes, saldo_conta,
                              total_fatura, vencimento_fatura)
from financas.forms import ContaForm, LancamentoForm
from financas.models import Acerto, Conta, Divisao, Lancamento


ABAS = [("minhas", "Minhas"), ("casal", "Casal"), ("casa", "Casa")]
SALDO_ROTULO = {"minhas": "Saldo nas minhas contas", "casal": "Saldo nas contas do casal", "casa": "Saldo nas contas da casa"}


def _mes_ano(ano, mes, delta):
    n = ano * 12 + mes - 1 + delta
    return n // 12, n % 12 + 1


def _ano_mes(request, padrao):
    try:
        ano, mes = int(request.GET["ano"]), int(request.GET["mes"])
        if not (1 <= mes <= 12 and 2 <= ano <= 9998):
            raise ValueError
    except (KeyError, ValueError):
        return padrao
    return ano, mes


def inicio(request):
    hoje = timezone.localdate()
    aba = request.GET.get("aba")
    if aba not in dict(ABAS):
        aba = "minhas"
    ano, mes = _ano_mes(request, (hoje.year, hoje.month))
    r = resumo_mes(request.user, aba, ano, mes)
    linhas = []
    for c, saldo in r.contas:
        linha = {"conta": c, "valor": saldo}
        if c.tipo == Conta.Tipo.CARTAO and c.dia_fechamento and c.dia_vencimento:
            fa, fm = fatura_atual(c, hoje)
            linha.update(valor=total_fatura(c, fa, fm), vence=vencimento_fatura(c, fa, fm))
        linhas.append(linha)
    ctx = {"nav": "financas", "abas": ABAS, "ativa": aba, "resumo": r, "linhas": linhas, "rotulo": SALDO_ROTULO[aba],
           "mes_nome": f"{MESES_LONGOS[mes - 1].capitalize()} {ano}",
           "mes_ant": _mes_ano(ano, mes, -1), "mes_prox": _mes_ano(ano, mes, 1), "ano": ano, "mes": mes}
    if aba != "casa":
        o = outro(request.user)
        divididas = list(Lancamento.objects.filter(divisao__isnull=False, conta__visibilidade="pessoal", data__year=ano, data__month=mes)
                         .select_related("conta", "categoria", "divisao").order_by("-data", "-pk"))
        pagou = {request.user.pk: Decimal("0"), o and o.pk: Decimal("0")}
        for l in divididas:
            l.sua_parte = l.valor - l.divisao.parte_outro if l.conta.dono_id == request.user.pk else l.divisao.parte_outro
            pagou[l.conta.dono_id] += l.valor
        saldo = saldo_acerto(request.user)
        ctx.update(divididas=divididas, outro=o, saldo=saldo, abs_saldo=abs(saldo),
                   voce_pagou=pagou[request.user.pk], outro_pagou=pagou[o and o.pk])
    return render(request, "financas/contas.html", ctx)


@require_POST
def acertar(request):
    saldo = saldo_acerto(request.user)
    if saldo == 0:
        messages.info(request, "Nada a acertar: vocês estão quites.")
    else:
        o = outro(request.user)
        de, para = (o, request.user) if saldo > 0 else (request.user, o)
        Acerto.objects.create(de=de, para=para, valor=abs(saldo), criado_por=request.user)
        messages.success(request, "Acerto registrado.")
    return redirect("/financas/")


def _salvar_conta(request, conta=None):
    form = ContaForm(request.POST or None, instance=conta, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if conta is None:
            obj.dono = request.user
        obj.save()
        return redirect("/financas/")
    return render(request, "financas/conta_form.html", {
        "nav": "financas", "form": form, "conta": conta,
        "saldo": saldo_conta(conta) if conta else None,
        "lancamentos": conta and lancamentos_visiveis(request.user).filter(conta=conta)[:20]})


def conta_nova(request):
    return _salvar_conta(request)


def conta(request, pk):
    return _salvar_conta(request, obter_visivel(Conta.objects.all(), request.user, pk=pk))


@require_POST
def conta_apagar(request, pk):
    c = obter_do_dono(Conta.objects.all(), request.user, pk=pk)
    try:
        c.delete()
    except ProtectedError:
        messages.error(request, "Esta conta tem lançamentos e não pode ser apagada.")
        return redirect(f"/financas/contas/{c.pk}/")
    return redirect("/financas/")


def _salvar_lancamento(request, lanc=None):
    inicial = {k: v for k, v in request.GET.items() if k in ("tipo", "conta_destino", "valor")} if lanc is None else None
    form = LancamentoForm(request.POST or None, instance=lanc, usuario=request.user, initial=inicial)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if lanc is None:
            obj.criado_por = request.user
        with transaction.atomic():
            obj.save()
            form.salvar_divisao(obj)
        return redirect("/financas/")
    return render(request, "financas/lancamento_form.html", {"nav": "financas", "form": form, "lanc": lanc})


def lancar(request):
    return _salvar_lancamento(request)


def _do_usuario(request, pk):
    lanc = get_object_or_404(lancamentos_visiveis(request.user), pk=pk)
    contas = visiveis(Conta.objects.all(), request.user)
    # editar/apagar exige ver as duas contas; o divisor da conta pessoal do outro só enxerga
    if not contas.filter(pk=lanc.conta_id).exists() or (
            lanc.conta_destino_id and not contas.filter(pk=lanc.conta_destino_id).exists()):
        raise Http404
    return lanc


def lancamento_editar(request, pk):
    return _salvar_lancamento(request, _do_usuario(request, pk))


@require_POST
def lancamento_apagar(request, pk):
    _do_usuario(request, pk).delete()
    return redirect("/financas/")


def fatura(request, pk):
    c = obter_visivel(Conta.objects.filter(tipo=Conta.Tipo.CARTAO), request.user, pk=pk)
    if not (c.dia_fechamento and c.dia_vencimento):
        messages.error(request, "Preencha o dia de fechamento e de vencimento do cartão.")
        return redirect(f"/financas/contas/{c.pk}/")
    ano, mes = _ano_mes(request, fatura_atual(c, timezone.localdate()))
    ini, fim = periodo_fatura(c, ano, mes)
    abas = [(a, m, a == ano and m == mes, MESES_LONGOS[m - 1].capitalize()) for a, m in (_mes_ano(ano, mes, d) for d in (-1, 0, 1))]
    return render(request, "financas/cartao.html", {
        "nav": "financas", "conta": c, "abas": abas, "fim": fim, "vence": vencimento_fatura(c, ano, mes),
        "total": total_fatura(c, ano, mes),
        "lancamentos": lancamentos_visiveis(request.user).filter(conta=c, data__range=(ini, fim)).order_by("-data", "-pk")})
