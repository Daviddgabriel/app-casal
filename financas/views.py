from django.contrib import messages
from django.db.models import ProtectedError
from django.http import Http404
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.templatetags.formato import MESES_LONGOS
from core.acesso import obter_do_dono, obter_visivel, visiveis
from financas.calculo import (fatura_atual, lancamentos_visiveis, periodo_fatura, saldo_conta, total_fatura,
                              vencimento_fatura)
from financas.forms import ContaForm, LancamentoForm
from financas.models import Conta, Lancamento


def inicio(request):
    # Task 10 troca por o resumo do mês
    contas = list(visiveis(Conta.objects.all(), request.user))
    for c in contas:
        c.saldo = saldo_conta(c)
    return render(request, "financas/contas.html", {"nav": "financas", "contas": contas})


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
        obj.save()
        return redirect("/financas/")
    return render(request, "financas/lancamento_form.html", {"nav": "financas", "form": form, "lanc": lanc})


def lancar(request):
    return _salvar_lancamento(request)


def _do_usuario(request, pk):
    lanc = get_object_or_404(lancamentos_visiveis(request.user), pk=pk)
    if lanc.conta_destino_id and not visiveis(Conta.objects.all(), request.user).filter(pk=lanc.conta_destino_id).exists():
        raise Http404
    return lanc


def lancamento_editar(request, pk):
    return _salvar_lancamento(request, _do_usuario(request, pk))


@require_POST
def lancamento_apagar(request, pk):
    _do_usuario(request, pk).delete()
    return redirect("/financas/")


def _mes_ano(ano, mes, delta):
    n = ano * 12 + mes - 1 + delta
    return n // 12, n % 12 + 1


def fatura(request, pk):
    c = obter_visivel(Conta.objects.filter(tipo=Conta.Tipo.CARTAO), request.user, pk=pk)
    try:
        ano, mes = int(request.GET["ano"]), int(request.GET["mes"])
        if not (1 <= mes <= 12 and 2 <= ano <= 9998):
            raise ValueError
    except (KeyError, ValueError):
        ano, mes = fatura_atual(c, timezone.localdate())
    ini, fim = periodo_fatura(c, ano, mes)
    abas = [(a, m, a == ano and m == mes, MESES_LONGOS[m - 1].capitalize()) for a, m in (_mes_ano(ano, mes, d) for d in (-1, 0, 1))]
    return render(request, "financas/cartao.html", {
        "nav": "financas", "conta": c, "abas": abas, "fim": fim, "vence": vencimento_fatura(c, ano, mes),
        "total": total_fatura(c, ano, mes),
        "lancamentos": lancamentos_visiveis(request.user).filter(conta=c, data__range=(ini, fim)).order_by("-data", "-pk")})
