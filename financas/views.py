from django.contrib import messages
from django.db.models import ProtectedError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from financas.calculo import lancamentos_visiveis, saldo_conta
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
    form = LancamentoForm(request.POST or None, instance=lanc, usuario=request.user)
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
