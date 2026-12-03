from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
import json
import re
from urllib.parse import urlsplit
from datetime import timedelta

from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone

from contas_pagar.regras import vencendo
from core.acesso import visiveis
from core.models import InscricaoPush, Preferencia
from core.templatetags.formato import data_longa
from financas.calculo import resumo_mes
from lembretes.models import Lembrete

BASE64URL = re.compile(r"[A-Za-z0-9_-]+={0,2}")


class Entrar(LoginView):
    template_name = "core/entrar.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["usuarios"] = get_user_model().objects.filter(is_active=True).order_by("id")[:2]
        return ctx


def _cartao(usuario, aba, ano, mes):
    r = resumo_mes(usuario, aba, ano, mes)
    pct = round(r.saidas / r.entradas * 100) if r.entradas else None
    return {"saldo": r.saldo_contas, "pct": pct, "barra": min(pct, 100) if pct is not None else 0}


def inicio(request):
    agora = timezone.localtime()
    h = agora.hour
    saudacao = "Bom dia" if h < 12 else "Boa tarde" if h < 18 else "Boa noite"
    hoje = agora.date()
    amanha = agora.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    lembretes = visiveis(Lembrete.objects.filter(concluido_em=None, quando__lt=amanha), request.user).order_by("quando")
    return render(request, "core/inicio.html", {
        "nav": "inicio",
        "saudacao": f"{saudacao}, {request.user.first_name}",
        "hoje": data_longa(hoje),
        "lembretes": lembretes,
        "contas": vencendo(request.user, hoje),
        "mes": data_longa(hoje).split(" de ")[1].capitalize(),
        "minhas": _cartao(request.user, "minhas", hoje.year, hoje.month),
        "casal": _cartao(request.user, "casal", hoje.year, hoje.month),
        "vapid_public": settings.VAPID_PUBLIC_KEY,
    })


def _dados_push(request):
    try:
        d = json.loads(request.body)
        ep, p256dh, auth = d["endpoint"], d["keys"]["p256dh"], d["keys"]["auth"]
        u = urlsplit(ep)
        # só https com host: o worker faz POST nesse endereço
        if not (isinstance(ep, str) and len(ep) <= 1000 and u.scheme == "https" and u.hostname):
            return None
        for v, mx in ((p256dh, 200), (auth, 100)):
            if not (isinstance(v, str) and 0 < len(v) <= mx and BASE64URL.fullmatch(v)):
                return None
        return ep, p256dh, auth
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


@require_POST
def push_inscrever(request):
    d = _dados_push(request)
    if not d:
        return JsonResponse({"erro": "dados inválidos"}, status=400)
    InscricaoPush.objects.update_or_create(
        endpoint=d[0], defaults={"usuario": request.user, "p256dh": d[1], "auth": d[2]})
    return JsonResponse({"ok": True})


@require_POST
def push_remover(request):
    d = _dados_push(request)
    if not d:
        return JsonResponse({"erro": "dados inválidos"}, status=400)
    InscricaoPush.objects.filter(endpoint=d[0], usuario=request.user).delete()
    return JsonResponse({"ok": True})


def tudo(request):
    return render(request, "core/tudo.html", {"nav": "tudo"})


@require_POST
def tema(request):
    t = request.POST.get("tema")
    if t not in dict(Preferencia.TEMAS):
        return HttpResponseBadRequest("tema inválido")
    Preferencia.objects.update_or_create(usuario=request.user, defaults={"tema": t})
    return redirect("tudo")


def manifest(request):
    return JsonResponse({
        "name": settings.NOME_APP,
        "short_name": settings.NOME_APP,
        "display": "standalone",
        "start_url": "/",
        "background_color": "#F7F6F3",
        "theme_color": "#1C1B22",
    })  # ponytail: sem ícones PNG ainda; o Chrome instala, mas sem ícone próprio


def sw(request):
    with open(settings.BASE_DIR / "core/static/core/sw.js", encoding="utf-8") as f:
        return HttpResponse(f.read(), content_type="application/javascript")
