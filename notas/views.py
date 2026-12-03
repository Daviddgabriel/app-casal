from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade
from notas.forms import NotaForm
from notas.models import Nota

ABAS = [("todas", "Todas"), ("minhas", "Minhas"), ("casal", "Casal"), ("casa", "Casa")]


def lista(request):
    aba = request.GET.get("aba", "todas")
    if aba not in dict(ABAS):
        aba = "todas"
    qs = visiveis(Nota.objects.all(), request.user)
    if aba == "minhas":
        qs = qs.filter(dono=request.user, visibilidade=Visibilidade.PESSOAL)
    elif aba != "todas":
        qs = qs.filter(visibilidade=aba)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(titulo__icontains=q) | Q(texto__icontains=q))
    return render(request, "notas/lista.html", {
        "nav": "tudo", "abas": ABAS, "ativa": aba, "q": q, "notas": qs.order_by("-atualizado_em"),
        "form": NotaForm(usuario=request.user, initial={"visibilidade": Visibilidade.PESSOAL}),
    })


def _salvar(request, nota=None):
    form = NotaForm(request.POST or None, instance=nota, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if nota is None:
            obj.dono = request.user
        obj.save()
        return redirect("/notas/")
    return render(request, "notas/form.html", {"nav": "tudo", "form": form, "nota": nota})


def nova(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Nota.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Nota.objects.all(), request.user, pk=pk).delete()
    return redirect("/notas/")
