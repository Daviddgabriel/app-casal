from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.votos import pode_mudar, resumo
from desejos.forms import IdeiaForm
from desejos.models import Ideia

ABAS = [("ideias", "Ideias"), ("decididas", "Decididas"), ("feitas", "Feitas")]
SITUACAO = {"ideias": "ideia", "decididas": "decidida", "feitas": "feita"}


def lista(request):
    aba = request.GET.get("aba", "ideias")
    if aba not in SITUACAO:
        aba = "ideias"
    ideias = list(visiveis(Ideia.objects.filter(situacao=SITUACAO[aba]), request.user))
    for i in ideias:
        i.v = resumo(i)
        i.quero = request.user.pk in {u.pk for u, q in i.v["itens"] if q}
    return render(request, "desejos/lista.html", {"nav": "tudo", "abas": ABAS, "ativa": aba, "ideias": ideias})


def _salvar(request, i=None):
    form = IdeiaForm(request.POST or None, instance=i)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if i is None:
            obj.dono, obj.visibilidade = request.user, "casal"
        obj.save()
        return redirect("/desejos/")
    return render(request, "desejos/form.html", {"nav": "tudo", "form": form, "i": i})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Ideia.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Ideia.objects.all(), request.user, pk=pk).delete()
    return redirect("/desejos/")


@require_POST
def quero(request, pk):
    i = obter_visivel(Ideia.objects.all(), request.user, pk=pk)
    if i.querem.filter(pk=request.user.pk).exists():
        i.querem.remove(request.user)
    else:
        i.querem.add(request.user)
    aba = request.POST.get("aba")
    return redirect(f"/desejos/?aba={aba}" if aba in SITUACAO else "/desejos/")


@require_POST
def situacao(request, pk):
    i = obter_visivel(Ideia.objects.all(), request.user, pk=pk)
    para = request.POST.get("para")
    if para not in SITUACAO.values() or not pode_mudar(i, para):
        return HttpResponseBadRequest("Mudança de situação inválida")
    i.situacao = para
    i.save()
    return redirect("/desejos/")
