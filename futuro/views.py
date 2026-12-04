from itertools import groupby

from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from futuro.forms import PlanoForm
from futuro.models import Plano


def lista(request):
    planos = visiveis(Plano.objects.all(), request.user).order_by("ano", "titulo")
    anos = [(ano, [(p, p.meta_ligada(), p.projeto_ligado()) for p in grupo])
            for ano, grupo in groupby(planos, key=lambda p: p.ano)]
    return render(request, "futuro/lista.html", {"nav": "tudo", "anos": anos})


def _salvar(request, plano=None):
    form = PlanoForm(request.POST or None, instance=plano, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if plano is None:
            obj.dono = request.user
        obj.save()
        return redirect("/futuro/")
    return render(request, "futuro/form.html", {"nav": "tudo", "form": form, "plano": plano})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Plano.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Plano.objects.all(), request.user, pk=pk).delete()
    return redirect("/futuro/")
