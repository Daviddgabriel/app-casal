from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade
from futuro.models import inicial_do_plano, ligar_ao_plano
from projetos.forms import EtapaForm, ProjetoForm
from projetos.models import Etapa, Projeto

ABAS = [("todos", "Todos"), ("meus", "Meus"), ("casal", "Casal")]


def lista(request):
    aba = request.GET.get("aba", "todos")
    if aba not in dict(ABAS):
        aba = "todos"
    qs = visiveis(Projeto.objects.all(), request.user)
    if aba == "meus":
        qs = qs.filter(dono=request.user, visibilidade=Visibilidade.PESSOAL)
    elif aba == "casal":
        qs = qs.filter(visibilidade__in=["casal", "casa"])
    projetos = sorted(qs.order_by("titulo"), key=lambda p: p.situacao == "concluido")  # sort estável
    return render(request, "projetos/lista.html", {
        "nav": "tudo", "abas": ABAS, "ativa": aba,
        "projetos": [(p, *p.progresso(), p.proximo_passo()) for p in projetos]})


def _salvar(request, projeto=None):
    form = ProjetoForm(request.POST or None, instance=projeto, usuario=request.user,
        initial=None if projeto else inicial_do_plano(request))
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if projeto is None:
            obj.dono = request.user
        obj.save()
        if projeto is None and ligar_ao_plano(request, obj, "projeto"):
            return redirect("/futuro/")
        return redirect(f"/projetos/{obj.pk}/")
    return render(request, "projetos/form.html", {"nav": "tudo", "form": form, "projeto": projeto})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Projeto.objects.all(), request.user, pk=pk))


def detalhe(request, pk):
    p = obter_visivel(Projeto.objects.all(), request.user, pk=pk)
    return render(request, "projetos/detalhe.html", {"nav": "tudo", "projeto": p, "etapas": p.etapas.all(),
                                                      "progresso": p.progresso(), "proximo": p.proximo_passo()})


@require_POST
def apagar(request, pk):
    obter_do_dono(Projeto.objects.all(), request.user, pk=pk).delete()
    return redirect("/projetos/")


def _etapa(request, pk):
    e = get_object_or_404(Etapa, pk=pk)
    obter_visivel(Projeto.objects.all(), request.user, pk=e.projeto_id)  # 404 se o projeto não é visível
    return e


@require_POST
def etapa_nova(request, pk):
    p = obter_visivel(Projeto.objects.all(), request.user, pk=pk)
    f = EtapaForm(request.POST)
    if f.is_valid():
        Etapa.objects.create(projeto=p, texto=f.cleaned_data["texto"])
    else:
        messages.error(request, "Escreva a etapa (até 200 caracteres).")
    return redirect(f"/projetos/{p.pk}/")


@require_POST
def etapa_alternar(request, pk):
    e = _etapa(request, pk)
    e.feita = not e.feita
    e.save()
    return redirect(f"/projetos/{e.projeto_id}/")


@require_POST
def etapa_apagar(request, pk):
    e = _etapa(request, pk)
    e.delete()
    return redirect(f"/projetos/{e.projeto_id}/")
