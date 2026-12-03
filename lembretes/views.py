from datetime import timedelta

from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade
from core.usuarios import outro
from lembretes.forms import LembreteForm
from lembretes.models import Lembrete
from lembretes.regras import marcar_feito

ABAS = [("todos", "Todos"), ("meus", "Meus"), ("casal", "Casal"), ("casa", "Casa")]


def _status(l, usuario, parceiro):
    """Progresso de quem já marcou, quando precisa dos dois."""
    partes = list(l.partes.all())
    if l.concluido_em or len(partes) != 1 or not parceiro:
        return ""
    quem = partes[0].usuario
    falta = parceiro if quem.pk == usuario.pk else usuario
    return f"{quem.first_name} feito, falta {falta.first_name}"


def lista(request):
    aba = request.GET.get("aba", "todos")
    if aba not in dict(ABAS):
        aba = "todos"
    concluidos = request.GET.get("concluidos") == "1"
    qs = visiveis(Lembrete.objects.all(), request.user).prefetch_related("partes__usuario")
    if aba == "meus":
        qs = qs.filter(dono=request.user, visibilidade=Visibilidade.PESSOAL)
    elif aba != "todos":
        qs = qs.filter(visibilidade=aba)
    qs = qs.exclude(concluido_em=None) if concluidos else qs.filter(concluido_em=None)
    agora = timezone.localtime()
    hoje = agora.date()
    parceiro = outro(request.user)
    grupos = {"Atrasados": [], "Hoje": [], "Amanhã": [], "Próximos dias": []}
    for l in qs.order_by("quando"):
        l.status = _status(l, request.user, parceiro)
        dia = timezone.localtime(l.quando).date()
        if concluidos or dia >= hoje + timedelta(days=2):
            chave = "Próximos dias" if not concluidos else "Concluídos"
        elif l.quando < agora:
            chave = "Atrasados"
        elif dia == hoje:
            chave = "Hoje"
        else:
            chave = "Amanhã"
        grupos.setdefault(chave, []).append(l)
    return render(request, "lembretes/lista.html", {
        "nav": "lembretes", "abas": ABAS, "ativa": aba, "concluidos": concluidos,
        "grupos": [(t, ls) for t, ls in grupos.items() if ls],
    })


def _salvar(request, lembrete=None):
    form = LembreteForm(request.POST or None, instance=lembrete, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if lembrete is None:
            obj.dono = request.user
        elif "quando" in form.changed_data:
            obj.notificado_em = None
        obj.save()
        return redirect("/lembretes/")
    return render(request, "lembretes/form.html", {"nav": "lembretes", "form": form, "lembrete": lembrete})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Lembrete.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Lembrete.objects.all(), request.user, pk=pk).delete()
    return redirect("/lembretes/")


@require_POST
def feito(request, pk):
    marcar_feito(obter_visivel(Lembrete.objects.all(), request.user, pk=pk), request.user)
    return redirect("/lembretes/")
