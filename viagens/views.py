from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.votos import pode_mudar, resumo
from viagens.forms import ViagemForm
from viagens.models import Ponto, Viagem

ABAS = [("ideias", "Ideias"), ("decididas", "Decididas"), ("feitas", "Feitas")]
SITUACAO = {"ideias": "ideia", "decididas": "decidida", "feitas": "feita"}


def _quero(v, usuario):
    return any(u.pk == usuario.pk and q for u, q in v.v["itens"])


def lista(request):
    aba = request.GET.get("aba", "ideias")
    if aba not in SITUACAO:
        aba = "ideias"
    viagens = list(visiveis(Viagem.objects.filter(situacao=SITUACAO[aba]), request.user).prefetch_related("pontos"))
    for v in viagens:
        v.v = resumo(v)
        v.pros = sum(1 for p in v.pontos.all() if p.pro)
        v.contras = len(v.pontos.all()) - v.pros
    return render(request, "viagens/lista.html", {"nav": "tudo", "abas": ABAS, "ativa": aba, "viagens": viagens})


def detalhe(request, pk):
    v = obter_visivel(Viagem.objects.all(), request.user, pk=pk)
    v.v = resumo(v)
    pontos = list(v.pontos.select_related("autor"))
    for p in pontos:
        p.pode_apagar = request.user.pk in (p.autor_id, v.dono_id)
    return render(request, "viagens/detalhe.html", {
        "nav": "tudo", "v": v, "quero": _quero(v, request.user), "guardado": v.guardado(),
        "pros": [p for p in pontos if p.pro], "contras": [p for p in pontos if not p.pro]})


def _salvar(request, v=None):
    form = ViagemForm(request.POST or None, instance=v, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if v is None:
            obj.dono, obj.visibilidade = request.user, "casal"
        obj.save()
        return redirect(f"/viagens/{obj.pk}/")
    return render(request, "viagens/form.html", {"nav": "tudo", "form": form, "v": v})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Viagem.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Viagem.objects.all(), request.user, pk=pk).delete()
    return redirect("/viagens/")


@require_POST
def quero(request, pk):
    v = obter_visivel(Viagem.objects.all(), request.user, pk=pk)
    if v.querem.filter(pk=request.user.pk).exists():
        v.querem.remove(request.user)
    else:
        v.querem.add(request.user)
    return redirect(f"/viagens/{v.pk}/")


@require_POST
def situacao(request, pk):
    v = obter_visivel(Viagem.objects.all(), request.user, pk=pk)
    para = request.POST.get("para")
    if para not in SITUACAO.values() or not pode_mudar(v, para):
        return HttpResponseBadRequest("Mudança de situação inválida")
    v.situacao = para
    v.save()
    return redirect(f"/viagens/{v.pk}/")


@require_POST
def ponto(request, pk):
    v = obter_visivel(Viagem.objects.all(), request.user, pk=pk)
    texto = request.POST.get("texto", "").strip()[:200]
    if texto:
        Ponto.objects.create(viagem=v, texto=texto, pro=bool(request.POST.get("pro")), autor=request.user)
    return redirect(f"/viagens/{v.pk}/")


@require_POST
def ponto_apagar(request, pk):
    p = Ponto.objects.select_related("viagem").filter(pk=pk).first()
    if p is None:
        raise Http404
    v = obter_visivel(Viagem.objects.all(), request.user, pk=p.viagem_id)
    if request.user.pk not in (p.autor_id, v.dono_id):
        raise Http404
    p.delete()
    return redirect(f"/viagens/{v.pk}/")
