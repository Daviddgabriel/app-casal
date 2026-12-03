from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from contas_pagar.models import ContaPagar
from contas_pagar.regras import vencendo
from lembretes import push
from lembretes.models import Lembrete


def _destinatarios(item):
    ativos = get_user_model().objects.filter(is_active=True)
    return [item.dono] if item.visibilidade == "pessoal" else list(ativos)


def rodar_uma_vez(agora):
    for l in Lembrete.objects.filter(quando__lte=agora, concluido_em=None, notificado_em=None).select_related("dono"):
        for u in _destinatarios(l):
            push.enviar(u, "Você tem um lembrete")
        l.notificado_em = agora  # marca mesmo sem aparelho inscrito, senão repetiria para sempre
        l.save(update_fields=["notificado_em"])
    hoje = timezone.localdate(agora)
    donos = get_user_model().objects.filter(is_active=True)
    avisadas = set()
    for u in donos:
        for c in vencendo(u, hoje).filter(aviso_enviado_em=None).select_related("dono"):
            if c.pk in avisadas:
                continue
            avisadas.add(c.pk)
            for d in _destinatarios(c):
                push.enviar(d, "Você tem uma conta vencendo")
            ContaPagar.objects.filter(pk=c.pk).update(aviso_enviado_em=agora)
