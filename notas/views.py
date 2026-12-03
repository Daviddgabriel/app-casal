from django import forms
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade
from notas.forms import NotaForm, fotos_do_post
from notas.models import FotoNota, Nota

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
        "nav": "tudo", "abas": ABAS, "ativa": aba, "q": q, "notas": qs.order_by("-atualizado_em").prefetch_related("fotos"),
        "form": NotaForm(usuario=request.user, initial={"visibilidade": Visibilidade.PESSOAL}),
    })


def _salvar(request, nota=None):
    form = NotaForm(request.POST or None, instance=nota, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            fotos = fotos_do_post(request)
        except forms.ValidationError as e:
            form.add_error(None, e)
        else:
            with transaction.atomic():
                obj = form.save(commit=False)
                if nota is None:
                    obj.dono = request.user
                obj.save()
                for f in fotos:
                    FotoNota.objects.create(nota=obj, arquivo=f)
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


def _foto_visivel(request, pk):
    return get_object_or_404(FotoNota, pk=pk, nota__in=visiveis(Nota.objects.all(), request.user))


def foto(request, pk):
    r = FileResponse(_foto_visivel(request, pk).arquivo.open("rb"), content_type="image/jpeg")
    r["Cache-Control"] = "private, max-age=86400"
    return r


@require_POST
def foto_apagar(request, pk):
    f = _foto_visivel(request, pk)
    f.delete()
    return redirect(f"/notas/{f.nota_id}/editar/")
