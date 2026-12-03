from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from contas_pagar.models import ContaPagar
from lembretes.models import Lembrete

User = get_user_model()


class Inicio(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12, first_name="Ana")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="Beto")
        self.agora = timezone.now()
        self.hoje = timezone.localdate()

    def test_nao_mostra_pessoal_do_outro(self):
        Lembrete.objects.create(dono=self.a, visibilidade="pessoal", titulo="Segredo da Ana", quando=self.agora)
        ContaPagar.objects.create(dono=self.a, visibilidade="pessoal", descricao="Conta secreta", valor=5,
                                  vencimento=self.hoje)
        self.client.force_login(self.b)
        r = self.client.get("/")
        self.assertNotContains(r, "Segredo da Ana")
        self.assertNotContains(r, "Conta secreta")
        self.client.force_login(self.a)
        r = self.client.get("/")
        self.assertContains(r, "Segredo da Ana")
        self.assertContains(r, "Conta secreta")

    def test_hoje_traz_atrasado_e_esconde_concluido_e_amanha(self):
        mk = lambda t, q, **kw: Lembrete.objects.create(dono=self.a, visibilidade="casal", titulo=t, quando=q, **kw)
        mk("Atrasado X", self.agora - timedelta(days=2))
        mk("Feito X", self.agora, concluido_em=self.agora)
        mk("Futuro X", self.agora + timedelta(days=3))
        l = mk("Hoje X", self.agora)
        self.client.force_login(self.a)
        r = self.client.get("/")
        self.assertContains(r, "Atrasado X")
        self.assertContains(r, "Hoje X")
        self.assertContains(r, f"/lembretes/{l.pk}/feito/")
        self.assertNotContains(r, "Feito X")
        self.assertNotContains(r, "Futuro X")

    def test_vazio_cartoes_e_botao_push(self):
        self.client.force_login(self.a)
        r = self.client.get("/")
        for t in ("Nada para hoje", "Nenhuma conta vencendo", "Minhas contas", "Do casal",
                  "Ativar avisos neste aparelho", "/notas/nova/"):
            self.assertContains(r, t)
