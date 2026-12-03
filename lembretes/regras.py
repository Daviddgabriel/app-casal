import calendar
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from lembretes.models import ParteConcluida


def proxima(quando, repeticao):
    quando = timezone.localtime(quando)  # dia/mês pelo relógio de São Paulo, não pelo UTC do banco
    if repeticao == "diaria":
        return quando + timedelta(days=1)
    if repeticao == "semanal":
        return quando + timedelta(days=7)
    if repeticao == "mensal":
        mes = quando.month % 12 + 1
        ano = quando.year + (quando.month == 12)
        return quando.replace(year=ano, month=mes, day=min(quando.day, calendar.monthrange(ano, mes)[1]))
    return quando


def marcar_feito(lembrete, usuario):
    if lembrete.precisa_dos_dois:
        ParteConcluida.objects.get_or_create(lembrete=lembrete, usuario=usuario)
        ativos = set(get_user_model().objects.filter(is_active=True).values_list("pk", flat=True))
        if not ativos <= set(lembrete.partes.values_list("usuario_id", flat=True)):
            return
    if lembrete.repeticao == "nenhuma":
        lembrete.concluido_em = timezone.now()
    else:
        lembrete.quando = proxima(lembrete.quando, lembrete.repeticao)
        while lembrete.quando <= timezone.now():  # atrasado: pula as ocorrências perdidas
            lembrete.quando = proxima(lembrete.quando, lembrete.repeticao)
        lembrete.notificado_em = None
        lembrete.partes.all().delete()
    lembrete.save()
