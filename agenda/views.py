from datetime import date, timedelta

from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from agenda.forms import CompromissoForm
from agenda.models import Compromisso
from agenda.regras import destinatarios
from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade

ABAS = [("todos", "Todos"), ("meus", "Meus"), ("casal", "Casal"), ("casa", "Casa")]
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
DIAS_LONGOS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def lista(request):
    aba = request.GET.get("aba", "todos")
    if aba not in dict(ABAS):
        aba = "todos"
    hoje = timezone.localdate()
    try:
        ref = date.fromisoformat(request.GET["semana"])
    except (KeyError, ValueError):
        ref = hoje
    seg = ref - timedelta(days=ref.weekday())
    dom = seg + timedelta(days=6)
    qs = visiveis(Compromisso.objects.filter(data__range=(seg, dom)), request.user)
    if aba == "meus":
        qs = qs.filter(dono=request.user, visibilidade=Visibilidade.PESSOAL)
    elif aba != "todos":
        qs = qs.filter(visibilidade=aba)
    por_dia = {}
    for c in qs.select_related("dono").order_by("data", "hora"):
        c.vao = destinatarios(c)
        por_dia.setdefault(c.data, []).append(c)
    dias = [{"d": seg + timedelta(days=i), "sigla": DIAS[i], "longo": DIAS_LONGOS[i],
             "hoje": seg + timedelta(days=i) == hoje, "itens": por_dia.get(seg + timedelta(days=i), [])} for i in range(7)]
    return render(request, "agenda/lista.html", {
        "nav": "tudo", "abas": ABAS, "ativa": aba, "dias": dias, "mes": f"{MESES[seg.month - 1]} {seg.year}",
        "anterior": seg - timedelta(days=7), "proxima": seg + timedelta(days=7), "semana": seg.isoformat(),
    })


def _salvar(request, c=None):
    form = CompromissoForm(request.POST or None, instance=c, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if c is None:
            obj.dono = request.user
        obj.save()
        return redirect(f"/agenda/?semana={obj.data.isoformat()}")
    return render(request, "agenda/form.html", {"nav": "tudo", "form": form, "c": c})


def novo(request):
    return _salvar(request)


def editar(request, pk):
    return _salvar(request, obter_visivel(Compromisso.objects.all(), request.user, pk=pk))


@require_POST
def apagar(request, pk):
    obter_do_dono(Compromisso.objects.all(), request.user, pk=pk).delete()
    return redirect("/agenda/")
