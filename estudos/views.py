from datetime import timedelta

from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.datas import semana
from estudos.forms import EstudoForm, SessaoForm
from metas.forms import ProgressoForm  # mesmo "somar/definir" das metas
from estudos.models import Estudo, Sessao


def _nivel(min_):
    return 0 if not min_ else 1 if min_ <= 30 else 2 if min_ <= 90 else 3


def lista(request):
    hoje = timezone.localdate()
    seg, dom, _, _ = semana(hoje)
    inicio = seg - timedelta(days=28)
    estudos = visiveis(Estudo.objects.all(), request.user)
    por_dia = dict(Sessao.objects.filter(estudo__in=estudos, data__range=(inicio, dom))
                   .values_list("data").annotate(t=Sum("minutos")))
    quadro = [(d, _nivel(por_dia.get(d, 0))) for d in (inicio + timedelta(days=i) for i in range(35))]
    semana_min = sum(m for d, m in por_dia.items() if seg <= d <= dom)
    cards = [(e, e.feito(), e.progresso()) for e in estudos.order_by("titulo")]
    return render(request, "estudos/lista.html", {
        "nav": "tudo", "quadro": quadro, "dias_estudados": sum(1 for _, n in quadro if n),
        "semana_min": semana_min, "semana_h": semana_min // 60, "semana_m": semana_min % 60,
        "estudos": cards, "hoje": hoje,
    })


def _salvar(request, estudo=None):
    form = EstudoForm(request.POST or None, instance=estudo)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if estudo is None:
            obj.dono, obj.visibilidade = request.user, "pessoal"
        obj.save()
        return redirect("/estudos/")
    sessoes = estudo.sessoes.order_by("-data", "-id")[:20] if estudo else []
    return render(request, "estudos/form.html", {"nav": "tudo", "form": form, "estudo": estudo, "sessoes": sessoes})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Estudo.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Estudo.objects.all(), request.user, pk=pk).delete()
    return redirect("/estudos/")


@require_POST
def sessao(request, pk):
    estudo = obter_visivel(Estudo.objects.all(), request.user, pk=pk)
    f = SessaoForm(request.POST)
    if not f.is_valid():
        messages.error(request, "Sessão não salva: os minutos vão de 1 a 1440 e a data precisa ser válida.")
        return redirect("/estudos/")
    f.instance.estudo = estudo
    f.save()
    return redirect("/estudos/")


@require_POST
def progresso(request, pk):
    estudo = obter_visivel(Estudo.objects.all(), request.user, pk=pk)
    novo = ProgressoForm(request.POST).novo(estudo.atual)
    if novo is None:
        messages.error(request, "Valor não salvo: confira o número.")
    else:
        estudo.atual = novo
        estudo.save()
    return redirect("/estudos/")


@require_POST
def sessao_apagar(request, pk):
    s = get_object_or_404(Sessao, pk=pk)
    obter_visivel(Estudo.objects.all(), request.user, pk=s.estudo_id)  # acesso pelo estudo: 404 se não for visível
    s.delete()
    return redirect(f"/estudos/{s.estudo_id}/editar/")
