"""Conferência geral (Task 14): dois usuários, um item pessoal/casal/casa em cada área, todas as telas."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from agenda.models import Compromisso
from contas_pagar.models import ContaPagar
from financas.models import Conta, Divisao, Lancamento
from futuro.models import Plano
from investimentos.models import Investimento
from lembretes.models import Lembrete
from metas.models import Meta
from notas.models import Nota
from pluggy.models import ConexaoPluggy
from projetos.models import Projeto

TELAS = ["/", "/tudo/", "/notas/", "/lembretes/", "/contas/", "/financas/", "/financas/?aba=minhas",
         "/financas/?aba=casal", "/financas/?aba=casa", "/financas/conexoes/", "/agenda/", "/investimentos/", "/investimentos/?aba=casal",
         "/metas/", "/metas/?aba=casal", "/projetos/", "/futuro/"]


class PrivacidadeGeral(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12, first_name="Ana")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="Beto")
        agora, hoje = timezone.now(), timezone.localdate()
        self.pessoal, self.casal, self.casa = [], [], []
        for vis, lista in (("pessoal", self.pessoal), ("casal", self.casal), ("casa", self.casa)):
            kw = dict(dono=self.a, visibilidade=vis)
            Nota.objects.create(texto=f"nota-{vis}", **kw)
            Lembrete.objects.create(titulo=f"lembrete-{vis}", quando=agora, **kw)
            ContaPagar.objects.create(descricao=f"pagar-{vis}", valor=10, vencimento=hoje, **kw)
            c = Conta.objects.create(nome=f"conta-{vis}", **kw)
            Lancamento.objects.create(conta=c, tipo="saida", valor=5, descricao=f"lanc-{vis}", criado_por=self.a)
            Compromisso.objects.create(titulo=f"agenda-{vis}", data=hoje, **kw)
            Investimento.objects.create(nome=f"invest-{vis}", **kw)
            Meta.objects.create(titulo=f"meta-{vis}", alvo=10, **kw)
            Projeto.objects.create(titulo=f"projeto-{vis}", **kw)
            Plano.objects.create(titulo=f"plano-{vis}", ano=hoje.year, **kw)
            lista += [f"nota-{vis}", f"lembrete-{vis}", f"pagar-{vis}", f"conta-{vis}", f"lanc-{vis}",
                      f"agenda-{vis}", f"invest-{vis}", f"meta-{vis}", f"projeto-{vis}", f"plano-{vis}"]
        ConexaoPluggy.objects.create(dono=self.a, item_id="item-pluggy-de-ana")
        # gasto dividido numa conta pessoal: o outro vê o gasto e o acerto, nunca a conta
        c = Conta.objects.create(dono=self.a, visibilidade="pessoal", nome="conta-oculta-da-ana")
        l = Lancamento.objects.create(conta=c, tipo="saida", valor=40, descricao="gasto-dividido", criado_por=self.a)
        Divisao.objects.create(lancamento=l, parte_outro=20, area="casal")

    def _paginas(self, usuario):
        self.client.force_login(usuario)
        urls = TELAS + [f"/financas/contas/{c.pk}/" for c in Conta.objects.filter(nome__startswith="conta-")]
        return "\n".join(self.client.get(u).content.decode() for u in urls)

    def test_b_nao_ve_nenhum_pessoal_de_a(self):
        for t in TELAS:
            self.client.force_login(self.b)
            r = self.client.get(t)
            self.assertEqual(r.status_code, 200, t)
            for texto in self.pessoal + ["item-pluggy-de-ana", "conta-oculta-da-ana"]:
                self.assertNotContains(r, texto, msg_prefix=t)

    def test_b_recebe_404_na_conta_pessoal_de_a(self):
        self.client.force_login(self.b)
        c = Conta.objects.get(nome="conta-pessoal")
        self.assertEqual(self.client.get(f"/financas/contas/{c.pk}/").status_code, 404)

    def test_b_ve_casal_e_casa(self):
        self.client.force_login(self.b)
        html = "\n".join(self.client.get(u).content.decode() for u in TELAS
                         + [f"/financas/contas/{c.pk}/" for c in Conta.objects.filter(visibilidade__in=["casal", "casa"])])
        for texto in self.casal + self.casa:
            self.assertIn(texto, html)

    def test_b_ve_gasto_dividido_sem_a_conta(self):
        self.client.force_login(self.b)
        r = self.client.get("/financas/?aba=casal")
        self.assertContains(r, "gasto-dividido")
        self.assertNotContains(r, "conta-oculta-da-ana")

    def test_a_ve_o_proprio_pessoal(self):
        html = self._paginas(self.a)  # inclui a página de cada conta
        for texto in self.pessoal + ["item-pluggy-de-ana", "conta-oculta-da-ana"]:
            self.assertIn(texto, html)
