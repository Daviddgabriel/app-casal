from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel
from investimentos.calculo import movimentar, resumo
from investimentos.forms import InvestimentoForm, MovimentoForm, ValorForm
from investimentos.models import Investimento

ABAS = [("meus", "Meus"), ("casal", "Casal")]


def lista(request):
    aba = request.GET.get("aba", "meus")
    if aba not in dict(ABAS):
        aba = "meus"
    return render(request, "investimentos/lista.html", {"nav": "tudo", "abas": ABAS, "ativa": aba,
                  "r": resumo(request.user, aba), "mes_atual": timezone.localdate()})


def _salvar(request, inv=None):
    form = InvestimentoForm(request.POST or None, instance=inv, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if inv is None:
            obj.dono = request.user
        obj.save()
        return redirect("/investimentos/" + ("?aba=casal" if obj.visibilidade != "pessoal" else ""))
    return render(request, "investimentos/form.html", {"nav": "tudo", "form": form, "inv": inv})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Investimento.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Investimento.objects.all(), request.user, pk=pk).delete()
    return redirect("/investimentos/")


def _volta(inv):
    return redirect("/investimentos/" + ("?aba=casal" if inv.visibilidade != "pessoal" else ""))


def movimento(request, pk):
    """Aporte ou resgate (?tipo=aporte|resgate no GET, campo tipo no POST)."""
    inv = obter_visivel(Investimento.objects.all(), request.user, pk=pk)
    tipo = (request.POST or request.GET).get("tipo")
    tipo = "resgate" if tipo == "resgate" else "aporte"
    form = MovimentoForm(request.POST or None, initial={"data": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        v = form.cleaned_data["valor"]
        try:
            movimentar(inv, request.user, -v if tipo == "resgate" else v, form.cleaned_data["data"])
        except ValidationError as e:
            form.add_error("valor", e)
        else:
            return _volta(inv)
    return render(request, "investimentos/movimento.html", {"nav": "tudo", "form": form, "inv": inv, "tipo": tipo})


def atualizar(request, pk):
    inv = obter_visivel(Investimento.objects.all(), request.user, pk=pk)
    form = ValorForm(request.POST or None, initial={"valor": inv.valor_atual})
    if request.method == "POST" and form.is_valid():
        inv.valor_atual = form.cleaned_data["valor"]
        inv.save(update_fields=["valor_atual", "atualizado_em"])
        return _volta(inv)
    return render(request, "investimentos/movimento.html", {"nav": "tudo", "form": form, "inv": inv, "tipo": "valor"})
