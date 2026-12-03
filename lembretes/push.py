import logging

import pywebpush
from django.conf import settings

from core.models import InscricaoPush

log = logging.getLogger(__name__)


def enviar(usuario, texto):
    """Manda `texto` a todos os aparelhos do usuário. Devolve quantos receberam."""
    if not (settings.VAPID_PRIVATE_KEY and settings.VAPID_PUBLIC_KEY):
        log.warning("Chaves VAPID ausentes: push não enviado.")
        return 0
    enviados = 0
    for i in InscricaoPush.objects.filter(usuario=usuario):
        try:
            pywebpush.webpush(
                {"endpoint": i.endpoint, "keys": {"p256dh": i.p256dh, "auth": i.auth}},
                data=f'{{"title": "{texto}"}}',  # texto fixo e genérico; nunca o conteúdo do lembrete
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": f"mailto:{settings.VAPID_EMAIL}"},
            )
            enviados += 1
        except pywebpush.WebPushException as e:
            if e.response is not None and e.response.status_code in (404, 410):
                i.delete()
            else:
                log.warning("Falha no push para %s: %s", usuario, e)
    return enviados
