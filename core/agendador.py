import logging

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from agenda.google import sincronizar_pendentes
from agenda.models import Compromisso
from agenda.regras import destinatarios, inicio
from contas_pagar.models import ContaPagar
from contas_pagar.regras import vencendo
from lembretes import push
from lembretes.models import Lembrete
from pluggy.sync import sincronizar_vencidas

log = logging.getLogger(__name__)
TOLERANCIA = timedelta(minutes=5)


def _destinatarios(item):
    ativos = get_user_model().objects.filter(is_active=True)
    return [item.dono] if item.visibilidade == "pessoal" else list(ativos)


def _enviar(usuarios, texto):
    for u in usuarios:
        try:
            push.enviar(u, texto)
        except Exception:
            log.exception("Falha ao avisar %s", u)


def _lembretes(agora):
    for l in Lembrete.objects.filter(quando__lte=agora, concluido_em=None, notificado_em=None).select_related("dono"):
        # reserva antes de enviar: marca mesmo sem aparelho inscrito e impede reenvio/corrida
        if Lembrete.objects.filter(pk=l.pk, notificado_em=None).update(notificado_em=agora):
            _enviar(_destinatarios(l), "Você tem um lembrete")


def _compromissos(agora):
    for c in Compromisso.objects.filter(aviso_em__lte=agora, avisado_em=None).select_related("dono"):
        # tolerância: "na hora" (aviso_min=0) é verificado alguns segundos depois do início
        if Compromisso.objects.filter(pk=c.pk, avisado_em=None).update(avisado_em=agora) and inicio(c) >= agora - TOLERANCIA:
            _enviar(destinatarios(c), "Você tem um compromisso")


def _contas(agora):
    hoje = timezone.localdate(agora)
    avisadas = set()
    for u in get_user_model().objects.filter(is_active=True):
        for c in vencendo(u, hoje).filter(aviso_enviado_em=None).select_related("dono"):
            if c.pk in avisadas:
                continue
            avisadas.add(c.pk)
            if ContaPagar.objects.filter(pk=c.pk, aviso_enviado_em=None).update(aviso_enviado_em=agora):
                _enviar(_destinatarios(c), "Você tem uma conta vencendo")


def rodar_uma_vez(agora):
    # cada bloco isolado: uma falha não pula os outros do mesmo ciclo
    for nome, fn in (("lembretes", lambda: _lembretes(agora)), ("compromissos", lambda: _compromissos(agora)),
                     ("contas", lambda: _contas(agora)), ("Pluggy", lambda: sincronizar_vencidas(agora)),
                     ("Google", sincronizar_pendentes)):
        try:
            fn()
        except Exception:
            log.exception("Falha no bloco %s do agendador", nome)
