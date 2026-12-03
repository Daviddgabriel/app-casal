from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from financas.calculo import saldo_conta
from financas.models import Categoria, Conta, Lancamento


def conta(dono, **kw):
    kw.setdefault("nome", "c")
    kw.setdefault("visibilidade", "casal")
    return Conta.objects.create(dono=dono, **kw)


def lanc(c, tipo, valor, **kw):
    return Lancamento.objects.create(conta=c, tipo=tipo, valor=Decimal(valor), criado_por=c.dono, **kw)


class Saldo(TestCase):
    def setUp(self):
        self.a = get_user_model().objects.create_user("a", password="x" * 12)

    def test_saldo_com_transferencia(self):
        nu = conta(self.a, saldo_inicial="1000")
        cart = conta(self.a, tipo="carteira")
        lanc(nu, "saida", "200")
        lanc(nu, "entrada", "50")
        lanc(nu, "transferencia", "100", conta_destino=cart)
        self.assertEqual(saldo_conta(nu), Decimal("750.00"))
        self.assertEqual(saldo_conta(cart), Decimal("100.00"))

    def test_saldo_ate_data(self):
        c = conta(self.a, saldo_inicial="10")
        lanc(c, "entrada", "5", data=date(2026, 1, 1))
        lanc(c, "entrada", "7", data=date(2026, 2, 1))
        self.assertEqual(saldo_conta(c, ate=date(2026, 1, 31)), Decimal("15.00"))
        self.assertIsInstance(saldo_conta(c), Decimal)

    def test_categorias_iniciais(self):
        self.assertEqual(set(Categoria.objects.values_list("nome", flat=True)),
                         {"Mercado", "Transporte", "Lazer", "Saúde", "Casa", "Assinaturas", "Renda", "Outros"})
