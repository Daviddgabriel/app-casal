from django.conf import settings
from django.db.models import F
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView, PasswordChangeView
from django import forms
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
import json
import re
from urllib.parse import urlsplit
from datetime import timedelta

from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone

from contas_pagar.regras import vencendo
from agenda.models import Compromisso
from core.acesso import visiveis
from core.fotos import preparar_foto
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
        "compromissos": visiveis(Compromisso.objects.filter(data=hoje), request.user).order_by(F("hora").asc(nulls_first=True)),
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
        "icons": [
            {"src": "/static/core/icones/icone-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/static/core/icones/icone-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/static/core/icones/icone-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    })


def sw(request):
    with open(settings.BASE_DIR / "core/static/core/sw.js", encoding="utf-8") as f:
        return HttpResponse(f.read(), content_type="application/javascript")


def perfil(request):
    pref, _ = Preferencia.objects.get_or_create(usuario=request.user)
    erros = []
    if request.method == "POST" and request.FILES.get("foto"):
        try:
            nova = preparar_foto(request.FILES["foto"], lado=400, quadrada=True)
        except forms.ValidationError as e:
            erros = e.messages
        else:
            antiga = pref.foto.name
            pref.foto.save(nova.name, nova)
            if antiga:
                pref.foto.storage.delete(antiga)
            return redirect("inicio")
    return render(request, "core/perfil.html", {"erros": erros, "tem_foto": bool(pref.foto)})


@require_POST
def perfil_remover(request):
    pref = Preferencia.objects.filter(usuario=request.user).first()
    if pref and pref.foto:
        pref.foto.delete()
    return redirect("inicio")


def foto_perfil(request, pk):
    pref = Preferencia.objects.filter(usuario_id=pk, usuario__is_active=True).exclude(foto="").first()
    if not pref:
        raise Http404
    r = FileResponse(pref.foto.open("rb"), content_type="image/jpeg")
    r["Cache-Control"] = "private, max-age=31536000, immutable"  # a URL muda (?v=) quando a foto muda
    return r


class TrocarSenha(PasswordChangeView):
    template_name = "core/senha.html"
    success_url = "/"

    def form_valid(self, form):
        r = super().form_valid(form)
        Preferencia.objects.filter(usuario=self.request.user).update(trocar_senha=False)
        return r
