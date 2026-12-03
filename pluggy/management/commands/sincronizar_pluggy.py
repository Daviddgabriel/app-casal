from django.core.management.base import BaseCommand

from pluggy.models import ConexaoPluggy
from pluggy.sync import atualizar


class Command(BaseCommand):
    help = "Sincroniza agora todas as conexões da Pluggy (ignora o intervalo de 6 h)."

    def handle(self, *args, **kw):
        for cx in ConexaoPluggy.objects.select_related("dono"):
            novos = atualizar(cx)
            self.stdout.write(f"{cx.item_id}: " + (f"{novos} novo(s)" if novos is not None else f"erro - {cx.erro}"))
