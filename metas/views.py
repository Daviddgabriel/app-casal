from django.contrib import messages
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade
from futuro.models import inicial_do_plano, ligar_ao_plano
from metas.forms import MetaForm, ProgressoForm
from metas.models import Meta

ABAS = [("minhas", "Minhas"), ("casal", "Casal")]


def lista(request):
    aba = request.GET.get("aba", "minhas")
    if aba not in dict(ABAS):
        aba = "minhas"
    concluidas = request.GET.get("concluidas") == "1"
    qs = visiveis(Meta.objects.all(), request.user).filter(concluida_em__isnull=not concluidas)
    qs = qs.filter(dono=request.user, visibilidade=Visibilidade.PESSOAL) if aba == "minhas" else qs.filter(visibilidade__in=["casal", "casa"])
    hoje = timezone.localdate()
    metas = [(m, m.atual_efetivo(), m.progresso(), m.ligados() if m.investimentos.exists() else None)
             for m in qs.order_by("prazo", "titulo").prefetch_related("investimentos")]
    return render(request, "metas/lista.html", {
        "nav": "tudo", "abas": ABAS, "ativa": aba, "metas": metas, "concluidas": concluidas,
        "ano": hoje.year, "faltam": (hoje.replace(month=12, day=31) - hoje).days,
    })


def _salvar(request, meta=None):
    form = MetaForm(request.POST or None, instance=meta, usuario=request.user,
        initial=None if meta else inicial_do_plano(request))
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if meta is None:
            obj.dono = request.user
        obj.save()
        form.save_m2m()
        if meta is None and ligar_ao_plano(request, obj, "meta"):
            return redirect("/futuro/")
        return redirect("/metas/" + ("?aba=casal" if obj.visibilidade != "pessoal" else ""))
    return render(request, "metas/form.html", {"nav": "tudo", "form": form, "meta": meta})


def nova(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Meta.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Meta.objects.all(), request.user, pk=pk).delete()
    return redirect("/metas/")


def _volta(meta):
    return redirect("/metas/" + ("?aba=casal" if meta.visibilidade != "pessoal" else ""))


@require_POST
def progresso(request, pk):
    meta = obter_visivel(Meta.objects.all(), request.user, pk=pk)
    if meta.investimentos.exists():  # ligada a investimentos: o valor vem deles (a tela nem mostra os botões)
        return HttpResponseBadRequest("Valor inválido")
    novo = ProgressoForm(request.POST).novo(meta.atual)
    if novo is None:
        messages.error(request, "Valor não salvo: confira o número.")
    else:
        meta.atual = novo
        meta.save()
    return _volta(meta)


@require_POST
def concluir(request, pk):
    meta = obter_visivel(Meta.objects.all(), request.user, pk=pk)
    meta.concluida_em = timezone.now()
    meta.save()
    return _volta(meta)


@require_POST
def reabrir(request, pk):
    meta = obter_visivel(Meta.objects.all(), request.user, pk=pk)
    meta.concluida_em = None
    meta.save()
    return _volta(meta)
