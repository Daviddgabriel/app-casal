from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from contas_pagar import regras
from contas_pagar.forms import ContaPagarForm, PagueiForm
from contas_pagar.models import ContaPagar
from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade
from core.templatetags.formato import MESES_LONGOS
from financas.models import Conta

ABAS = [("todas", "Todas"), ("minhas", "Minhas"), ("casal", "Casal"), ("casa", "Casa")]


def _soma(qs):
    return qs.aggregate(t=Sum("valor"))["t"] or Decimal("0.00")


def lista(request):
    aba = request.GET.get("aba", "todas")
    if aba not in dict(ABAS):
        aba = "todas"
    qs = visiveis(ContaPagar.objects.all(), request.user)
    if aba == "minhas":
        qs = qs.filter(dono=request.user, visibilidade=Visibilidade.PESSOAL)
    elif aba != "todas":
        qs = qs.filter(visibilidade=aba)
    hoje = timezone.localdate()
    inicio = hoje.replace(day=1)
    abertas = qs.filter(pago_em__isnull=True)
    pagas = qs.filter(pago_em__gte=inicio, pago_em__lt=(inicio + timedelta(days=32)).replace(day=1))
    # falta pagar: tudo que vence até o fim do mês (as atrasadas de meses anteriores entram)
    fim = (inicio + timedelta(days=32)).replace(day=1)
    return render(request, "contas_pagar/lista.html", {
        "nav": "tudo", "abas": ABAS, "ativa": aba, "mes": f"{MESES_LONGOS[hoje.month - 1].capitalize()} {hoje.year}",
        "mes_nome": MESES_LONGOS[hoje.month - 1], "hoje": hoje,
        "falta": _soma(abertas.filter(vencimento__lt=fim)), "pago": _soma(pagas),
        "semana": abertas.filter(vencimento__lte=hoje + timedelta(days=7)),
        "adiante": abertas.filter(vencimento__gt=hoje + timedelta(days=7)),
        "pagas": pagas.order_by("-pago_em"),
        "contas": visiveis(Conta.objects.all(), request.user),
    })


def _salvar(request, cp=None):
    form = ContaPagarForm(request.POST or None, instance=cp, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if cp is None:
            obj.dono = request.user
        obj.save()
        return redirect("/contas/")
    return render(request, "contas_pagar/form.html", {"nav": "tudo", "form": form, "cp": cp})


def nova(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(ContaPagar.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(ContaPagar.objects.all(), request.user, pk=pk).delete()
    return redirect("/contas/")


@require_POST
def paguei(request, pk):
    cp = obter_visivel(ContaPagar.objects.all(), request.user, pk=pk)
    form = PagueiForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Pagamento não registrado: confira a conta e a data.")
        return redirect("/contas/")
    regras.pagar(cp, request.user, form.cleaned_data["conta"], form.cleaned_data["data"] or timezone.localdate())
    return redirect("/contas/")
