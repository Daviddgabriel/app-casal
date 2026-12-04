import logging
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
from django.conf import settings

from agenda.models import Compromisso, ContaGoogle, EventoGoogle
from agenda.regras import destinatarios

log = logging.getLogger(__name__)

ESCOPO = "https://www.googleapis.com/auth/calendar.app.created"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/calendar/v3"
FUSO = "America/Sao_Paulo"
RECUSADO = "O Google recusou o acesso. Conecte de novo."


class Recusado(Exception):
    """O Google não aceita mais este acesso (token revogado, 401/403)."""


def configurado():
    return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)


def url_de_autorizacao(redirect_uri, state):
    return AUTH_URL + "?" + urlencode({
        "client_id": settings.GOOGLE_CLIENT_ID, "redirect_uri": redirect_uri, "response_type": "code",
        "scope": ESCOPO, "access_type": "offline", "prompt": "consent", "state": state})


def novo_state():
    return secrets.token_urlsafe(24)


def trocar_codigo(code, redirect_uri):
    """Devolve o refresh_token ou None."""
    r = requests.post(TOKEN_URL, data={
        "code": code, "client_id": settings.GOOGLE_CLIENT_ID, "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": redirect_uri, "grant_type": "authorization_code"}, timeout=15)
    return r.json().get("refresh_token") if r.status_code == 200 else None


def _token(conta):
    r = requests.post(TOKEN_URL, data={
        "client_id": settings.GOOGLE_CLIENT_ID, "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "refresh_token": conta.refresh_token, "grant_type": "refresh_token"}, timeout=15)
    if r.status_code == 401 or (r.status_code == 400 and r.json().get("error") == "invalid_grant"):
        raise Recusado
    r.raise_for_status()
    return r.json()["access_token"]


def _api(metodo, caminho, token, corpo=None):
    r = requests.request(metodo, API + caminho, headers={"Authorization": f"Bearer {token}"}, json=corpo, timeout=15)
    if r.status_code in (401, 403):
        raise Recusado
    return r


def _agenda(conta, token):
    if not conta.agenda_id:
        r = _api("POST", "/calendars", token, {"summary": "D&D", "timeZone": FUSO})
        r.raise_for_status()
        conta.agenda_id = r.json()["id"]
        conta.save(update_fields=["agenda_id"])
    return conta.agenda_id


def _corpo(c):
    if c.hora:
        ini = datetime.combine(c.data, c.hora)
        inicio, fim = ({"dateTime": t.isoformat(), "timeZone": FUSO} for t in (ini, ini + timedelta(hours=1)))
    else:
        inicio, fim = {"date": c.data.isoformat()}, {"date": (c.data + timedelta(days=1)).isoformat()}
    avisos = [] if c.aviso_min is None else [{"method": "popup", "minutes": c.aviso_min}]
    return {"summary": c.titulo, "location": c.local, "start": inicio, "end": fim,
            "reminders": {"useDefault": False, "overrides": avisos}}


def _enviar(c, conta, token):
    corpo = _corpo(c)
    ev = EventoGoogle.objects.filter(compromisso=c, usuario=conta.usuario).first()
    if ev:
        r = _api("PATCH", f"/calendars/{_agenda(conta, token)}/events/{ev.google_id}", token, corpo)
        if r.status_code != 404:  # 404 = apagado lá: cria de novo
            r.raise_for_status()
            return
    r = _api("POST", f"/calendars/{_agenda(conta, token)}/events", token, corpo)
    if r.status_code == 404:  # a agenda D&D foi apagada no Google
        conta.agenda_id = ""
        r = _api("POST", f"/calendars/{_agenda(conta, token)}/events", token, corpo)
    r.raise_for_status()
    EventoGoogle.objects.update_or_create(compromisso=c, usuario=conta.usuario, defaults={"google_id": r.json()["id"]})


def _apagar(ev, conta, token):
    r = _api("DELETE", f"/calendars/{_agenda(conta, token)}/events/{ev.google_id}", token)
    if r.status_code not in (404, 410):
        r.raise_for_status()
    ev.delete()


def _com_conta(conta, tokens, fn):
    """Roda fn(token); True se deu certo. Recusa do Google marca a conta; rede/5xx só tenta de novo."""
    if conta.erro or tokens.get(conta.pk, 0) is None:  # None = falhou nesta rodada: não insiste
        return False
    try:
        if conta.pk not in tokens:
            tokens[conta.pk] = _token(conta)
        fn(tokens[conta.pk])
        return True
    except Recusado:
        conta.erro = RECUSADO
        conta.save(update_fields=["erro"])
    except Exception:
        log.exception("Falha ao sincronizar com o Google (%s)", conta.usuario)
        tokens[conta.pk] = None
    return False


def sincronizar_pendentes():
    if not configurado():
        return
    try:
        contas = {c.usuario_id: c for c in ContaGoogle.objects.select_related("usuario")}
        tokens = {}
        for ev in EventoGoogle.objects.filter(compromisso=None):
            conta = contas.get(ev.usuario_id)
            if conta:
                _com_conta(conta, tokens, lambda t: _apagar(ev, conta, t))
        for c in Compromisso.objects.filter(google_pendente=True):
            alvo = {u.pk for u in destinatarios(c)}
            ok = True
            for uid in alvo & contas.keys():
                ok &= _com_conta(contas[uid], tokens, lambda t: _enviar(c, contas[uid], t))
            for ev in EventoGoogle.objects.filter(compromisso=c).exclude(usuario_id__in=alvo):
                conta = contas.get(ev.usuario_id)
                ok &= bool(conta) and _com_conta(conta, tokens, lambda t: _apagar(ev, conta, t))
            if ok:
                # update: save() religaria; condicionado a não ter sido editado durante o envio
                Compromisso.objects.filter(pk=c.pk, atualizado_em=c.atualizado_em).update(google_pendente=False)
    except Exception:
        log.exception("Falha ao sincronizar com o Google")
