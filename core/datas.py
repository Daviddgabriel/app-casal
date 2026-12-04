from datetime import date, timedelta

from django.utils import timezone


def semana(ref):
    seg = ref - timedelta(days=ref.weekday())
    return seg, seg + timedelta(days=6), seg - timedelta(days=7), seg + timedelta(days=7)


def semana_do_pedido(request):
    """semana() da data em ?semana=AAAA-MM-DD; hoje se faltar, for inválida ou estiver nos extremos do calendário."""
    hoje = timezone.localdate()
    try:
        return semana(date.fromisoformat(request.GET["semana"]))
    except (KeyError, ValueError, OverflowError):
        return semana(hoje)
