import logging
import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.agendador import rodar_uma_vez

log = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Dispara os avisos de lembretes e contas a pagar a cada 60 s."

    def add_arguments(self, parser):
        parser.add_argument("--uma-vez", action="store_true", help="Roda uma vez e sai.")

    def handle(self, *args, uma_vez=False, **kw):
        while True:
            try:
                rodar_uma_vez(timezone.now())
            except Exception:
                log.exception("Falha no agendador")
                if uma_vez:
                    raise
            if uma_vez:
                return
            time.sleep(60)
