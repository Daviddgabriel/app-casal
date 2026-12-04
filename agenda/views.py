from datetime import date, timedelta

import secrets

from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from agenda import google as g
from agenda.forms import CompromissoForm
from agenda.models import Compromisso, ContaGoogle
from agenda.regras import destinatarios
from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Visibilidade

ABAS = [("todos", "Todos"), ("meus", "Meus"), ("casal", "Casal"), ("casa", "Casa")]
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
DIAS_LONGOS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def _semana(ref):
    seg = ref - timedelta(days=ref.weekday())
    return seg, seg + timedelta(days=6), seg - timedelta(days=7), seg + timedelta(days=7)


def lista(request):
    aba = request.GET.get("aba", "todos")
    if aba not in dict(ABAS):
        aba = "todos"
    hoje = timezone.localdate()
    try:
        ref = date.fromisoformat(request.GET["semana"])
    except (KeyError, ValueError):
        ref = hoje
    try:
        seg, dom, anterior, proxima = _semana(ref)
    except OverflowError:  # ?semana nos extremos do calendário
        seg, dom, anterior, proxima = _semana(hoje)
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
        "anterior": anterior, "proxima": proxima, "semana": seg.isoformat(),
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


def google(request):
    return render(request, "agenda/google.html", {
        "nav": "tudo", "configurado": g.configurado(), "conta": ContaGoogle.objects.filter(usuario=request.user).first()})


def google_conectar(request):
    if not g.configurado():
        return redirect("/agenda/google/")
    request.session["google_state"] = g.novo_state()
    return redirect(g.url_de_autorizacao(request.build_absolute_uri("/agenda/google/retorno/"), request.session["google_state"]))


def google_retorno(request):
    esperado = request.session.pop("google_state", "")
    if not esperado or not secrets.compare_digest(esperado, request.GET.get("state", "")):
        return HttpResponseBadRequest("Pedido inválido. Volte e conecte de novo.")
    if "code" not in request.GET:  # recusou na tela do Google
        return redirect("/agenda/google/")
    token = g.trocar_codigo(request.GET["code"], request.build_absolute_uri("/agenda/google/retorno/"))
    if not token:
        return HttpResponseBadRequest("O Google não deu a permissão. Volte e conecte de novo.")
    ContaGoogle.objects.update_or_create(usuario=request.user, defaults={"refresh_token": token, "erro": ""})
    Compromisso.objects.update(google_pendente=True)  # envia também o que já existia
    return redirect("/agenda/google/")


@require_POST
def google_desconectar(request):
    ContaGoogle.objects.filter(usuario=request.user).delete()
    request.user.eventogoogle_set.all().delete()
    return redirect("/agenda/google/")
