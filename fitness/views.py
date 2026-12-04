from datetime import date, timedelta
from decimal import Decimal

from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.datas import semana
from fitness.forms import PesagemForm, TreinoForm
from fitness.models import Pesagem, Treino

ABAS = [("minha", "Minha"), ("casal", "Casal")]
DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def _semana(request):
    hoje = timezone.localdate()
    try:
        ref = date.fromisoformat(request.GET["semana"])
    except (KeyError, ValueError):
        ref = hoje
    try:
        return semana(ref)
    except OverflowError:  # ?semana nos extremos do calendário
        return semana(hoje)


def _aba(request):
    aba = request.POST.get("aba") or request.GET.get("aba")
    return aba if aba in dict(ABAS) else "minha"


def _volta(request, semana):
    return redirect(f"/fitness/?semana={semana.isoformat()}&aba={_aba(request)}")


def lista(request):
    aba = _aba(request)
    seg, dom, anterior, proxima = _semana(request)
    qs = visiveis(Treino.objects.filter(data__range=(seg, dom)), request.user)
    if aba == "casal":
        qs = qs.exclude(visibilidade="pessoal")
    treinos = list(qs.order_by("data", "id"))
    for t in treinos:
        t.dia = DIAS[t.data.weekday()]
    feitos = [t for t in treinos if t.feito]
    ctx = {"nav": "tudo", "abas": ABAS, "ativa": aba, "treinos": treinos, "seg": seg, "dom": dom,
           "anterior": anterior, "proxima": proxima, "semana": seg.isoformat(),
           "feitos": len(feitos), "total": len(treinos), "km": sum((t.km for t in feitos if t.km), Decimal("0")),
           "hoje": timezone.localdate()}
    if ctx["total"]:
        ctx["arco"] = round(194.8 * ctx["feitos"] / ctx["total"], 1)
    else:
        ctx["arco"] = 0
    if aba == "minha":
        pesos = list(Pesagem.objects.filter(usuario=request.user)[:5])
        ctx["pesos"] = pesos
        if pesos:
            ctx["peso"] = pesos[0]
            if len(pesos) > 1:
                ctx["dif"] = pesos[0].kg - pesos[1].kg
    return render(request, "fitness/lista.html", ctx)


def _salvar(request, t=None):
    form = TreinoForm(request.POST or None, instance=t, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if t is None:
            obj.dono = request.user
        obj.save()
        return _volta(request, obj.data)
    return render(request, "fitness/form.html", {"nav": "tudo", "form": form, "t": t, "aba": _aba(request)})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Treino.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    t = obter_do_dono(Treino.objects.all(), request.user, pk=pk)
    data = t.data
    t.delete()
    return _volta(request, data)


@require_POST
def feito(request, pk):
    t = obter_visivel(Treino.objects.all(), request.user, pk=pk)
    t.feito = not t.feito
    t.save()
    return _volta(request, t.data)


@require_POST
def repetir(request):
    seg, _, anterior, _ = _semana(request)
    meus = Treino.objects.filter(dono=request.user)
    for t in meus.filter(data__range=(anterior, seg - timedelta(days=1))):
        nova = t.data + timedelta(days=7)
        if not meus.filter(data=nova, descricao=t.descricao).exists():
            Treino.objects.create(dono=request.user, data=nova, descricao=t.descricao, visibilidade=t.visibilidade, km=t.km)
    return _volta(request, seg)


@require_POST
def peso(request):
    f = PesagemForm(request.POST)
    if not f.is_valid() or f.cleaned_data["data"] > timezone.localdate():
        return HttpResponseBadRequest("Peso inválido")
    f.instance.usuario = request.user
    f.save()
    return redirect("/fitness/")


@require_POST
def peso_apagar(request, pk):
    get_object_or_404(Pesagem, pk=pk, usuario=request.user).delete()
    return redirect("/fitness/")
