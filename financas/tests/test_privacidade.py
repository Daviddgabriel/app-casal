from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from core.testes_privacidade import PrivacidadeMixin
from financas.models import Categoria, Conta, Lancamento
from financas.tests.test_saldo import conta, lanc


class ContaPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/financas/"

    def criar(self, dono, visibilidade):
        return Conta.objects.create(dono=dono, visibilidade=visibilidade, nome=f"segredo-{visibilidade}")

    def urls_do_objeto(self, obj):
        return [("get", f"/financas/contas/{obj.pk}/"), ("post", f"/financas/contas/{obj.pk}/"),
                ("post", f"/financas/contas/{obj.pk}/apagar/")]

    def texto(self, obj):
        return obj.nome

    def url_apagar(self, obj):
        return f"/financas/contas/{obj.pk}/apagar/"

    def test_os_dois_veem_casal_e_casa(self):
        # a tela lista as contas da aba escolhida
        for vis in ("casal", "casa"):
            obj = self.criar(self.a, vis)
            self.client.force_login(self.b)
            self.assertContains(self.client.get(f"/financas/?aba={vis}"), self.texto(obj))
            obj.delete()


class DoisUsuarios(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="B")


class LancamentoRegras(DoisUsuarios):
    def test_lancamento_segue_a_conta(self):
        l = lanc(conta(self.a, visibilidade="pessoal"), "saida", "10")
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(f"/financas/lancamentos/{l.id}/editar/").status_code, 404)
        self.assertEqual(self.client.post(f"/financas/lancamentos/{l.id}/editar/", {}).status_code, 404)
        self.assertEqual(self.client.post(f"/financas/lancamentos/{l.id}/apagar/").status_code, 404)
        self.assertTrue(Lancamento.objects.filter(pk=l.pk).exists())

    def test_b_edita_e_apaga_lancamento_de_conta_casal(self):
        l = lanc(conta(self.a), "saida", "10")
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(f"/financas/lancamentos/{l.id}/editar/").status_code, 200)
        self.client.post(f"/financas/lancamentos/{l.id}/apagar/")
        self.assertFalse(Lancamento.objects.exists())

    def test_form_so_oferece_contas_visiveis(self):
        conta(self.a, nome="PessoalDeA", visibilidade="pessoal")
        conta(self.a, nome="CasalDeA")
        self.client.force_login(self.b)
        r = self.client.get("/financas/lancar/")
        self.assertContains(r, "CasalDeA")
        self.assertNotContains(r, "PessoalDeA")

    def test_nao_lanca_em_conta_pessoal_do_outro(self):
        c = conta(self.a, visibilidade="pessoal")
        self.client.force_login(self.b)
        r = self.client.post("/financas/lancar/", {"tipo": "saida", "valor": "5", "conta": c.pk, "data": "2026-12-03"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Lancamento.objects.exists())

    def test_transferencia_para_conta_pessoal_do_outro_recusada(self):
        origem = conta(self.a)
        dest = conta(self.a, nome="x", visibilidade="pessoal")
        self.client.force_login(self.b)
        self.client.post("/financas/lancar/", {"tipo": "transferencia", "valor": "5", "conta": origem.pk,
                                               "conta_destino": dest.pk, "data": "2026-12-03"})
        self.assertFalse(Lancamento.objects.exists())

    def test_transferencia_com_destino_que_virou_invisivel_da_404(self):
        origem = conta(self.a)
        dest = conta(self.a, nome="x", visibilidade="pessoal")
        l = lanc(origem, "transferencia", "5", conta_destino=dest)
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(f"/financas/lancamentos/{l.id}/editar/").status_code, 404)
        self.assertEqual(self.client.post(f"/financas/lancamentos/{l.id}/apagar/").status_code, 404)


class Formularios(DoisUsuarios):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.a)
        self.c = conta(self.a)

    def post(self, **kw):
        d = {"tipo": "saida", "valor": "12.50", "conta": self.c.pk, "data": "2026-12-03"}
        d.update(kw)
        return self.client.post("/financas/lancar/", d)

    def test_cria_com_criado_por_e_decimal(self):
        cat = Categoria.objects.get(nome="Mercado")
        self.assertRedirects(self.post(categoria=cat.pk, descricao="x"), "/financas/")
        l = Lancamento.objects.get()
        self.assertEqual((l.criado_por, l.valor, l.categoria), (self.a, Decimal("12.50"), cat))

    def test_valor_zero_ou_negativo_recusado(self):
        for v in ("0", "-5"):
            r = self.post(valor=v)
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "maior que zero")
        self.assertFalse(Lancamento.objects.exists())

    def test_transferencia_exige_destino_diferente(self):
        self.assertContains(self.post(tipo="transferencia"), "Escolha a conta de destino.")
        self.assertContains(self.post(tipo="transferencia", conta_destino=self.c.pk), "diferente")
        self.assertFalse(Lancamento.objects.exists())

    def test_destino_ignorado_se_nao_for_transferencia(self):
        d = conta(self.a, nome="d")
        self.post(conta_destino=d.pk)
        self.assertIsNone(Lancamento.objects.get().conta_destino)

    def test_data_padrao_hoje(self):
        from django.utils import timezone
        self.assertContains(self.client.get("/financas/lancar/"), timezone.localdate().isoformat())

    def test_cartao_exige_dias(self):
        r = self.client.post("/financas/contas/nova/", {"nome": "C", "tipo": "cartao", "saldo_inicial": "0"})
        self.assertContains(r, "Obrigatório para cartão.")
        r = self.client.post("/financas/contas/nova/", {"nome": "C", "tipo": "cartao", "saldo_inicial": "0",
                                                        "dia_fechamento": 32, "dia_vencimento": 5})
        self.assertContains(r, "1 a 31")
        r = self.client.post("/financas/contas/nova/", {"nome": "C", "tipo": "cartao", "saldo_inicial": "0",
                                                        "dia_fechamento": 28, "dia_vencimento": 5})
        self.assertRedirects(r, "/financas/")

    def test_conta_nova_pessoal_por_padrao_e_lista_mostra_saldo(self):
        self.client.post("/financas/contas/nova/", {"nome": "Nu", "tipo": "corrente", "saldo_inicial": "1234.56"})
        self.assertEqual(Conta.objects.get(nome="Nu").visibilidade, "pessoal")
        self.assertContains(self.client.get("/financas/"), "R$ 1.234,56")

    def test_conta_com_lancamentos_nao_apaga(self):
        lanc(self.c, "entrada", "1")
        r = self.client.post(f"/financas/contas/{self.c.pk}/apagar/", follow=True)
        self.assertContains(r, "não pode ser apagada")
        self.assertTrue(Conta.objects.filter(pk=self.c.pk).exists())

    def test_conta_sem_lancamentos_apaga(self):
        self.assertRedirects(self.client.post(f"/financas/contas/{self.c.pk}/apagar/"), "/financas/")
        self.assertFalse(Conta.objects.exists())

    def test_b_edita_conta_casal_sem_mudar_visibilidade(self):
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(f"/financas/contas/{self.c.pk}/"), 'name="visibilidade"')
        self.client.post(f"/financas/contas/{self.c.pk}/", {"nome": "Novo", "tipo": "corrente", "saldo_inicial": "0", "visibilidade": "pessoal"})
        self.c.refresh_from_db()
        self.assertEqual((self.c.nome, self.c.visibilidade), ("Novo", "casal"))
