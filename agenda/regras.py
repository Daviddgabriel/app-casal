from datetime import datetime, time

from django.utils import timezone

from core.usuarios import outro


def inicio(c):
    """Início local do compromisso; dia inteiro conta como 08:00."""
    return timezone.make_aware(datetime.combine(c.data, c.hora or time(8, 0)))


def destinatarios(c):
    o = outro(c.dono)
    if c.visibilidade == "pessoal" or o is None:
        return [c.dono]
    return {"dono": [c.dono], "outro": [o], "ambos": [c.dono, o]}[c.quem_vai]
