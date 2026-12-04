from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.testes_privacidade import PrivacidadeMixin
from investimentos.models import Investimento
from metas.models import Meta


class MetaPrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/metas/?aba=casal"

    def criar(self, dono, visibilidade):
        return Meta.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}", alvo=10)

    def urls_do_objeto(self, obj):
        return [("get", f"/metas/{obj.pk}/editar/"), ("post", f"/metas/{obj.pk}/editar/"),
                ("post", f"/metas/{obj.pk}/apagar/"), ("post", f"/metas/{obj.pk}/progresso/"),
                ("post", f"/metas/{obj.pk}/concluir/"), ("post", f"/metas/{obj.pk}/reabrir/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/metas/{obj.pk}/apagar/"

    def meta(self, **kw):
        return Meta.objects.create(**{"dono": self.a, "titulo": "m", "alvo": Decimal("10"), **kw})

    def inv(self, vis, valor, nome="inv", dono=None):
        return Investimento.objects.create(dono=dono or self.a, visibilidade=vis, nome=nome, valor_atual=Decimal(valor))

    def test_progresso_manual_e_limite_100(self):
        m = self.meta(atual=Decimal("2.5"))
        self.assertEqual((m.atual_efetivo(), m.progresso()), (Decimal("2.5"), 25))
        m.atual = Decimal("99")
        self.assertEqual(m.progresso(), 100)

    def test_somar_e_definir_valor(self):
        m = self.meta(atual=Decimal("1"))
        self.client.force_login(self.a)
        self.client.post(f"/metas/{m.pk}/progresso/", {"modo": "somar", "valor": "2"})
        m.refresh_from_db()
        self.assertEqual(m.atual, 3)
        self.client.post(f"/metas/{m.pk}/progresso/", {"modo": "definir", "valor": "9"})
        m.refresh_from_db()
        self.assertEqual(m.atual, 9)

    def test_valores_invalidos_recusados(self):
        m = self.meta(atual=Decimal("1"))
        self.client.force_login(self.a)
        for d in ({"modo": "somar", "valor": "0"}, {"modo": "somar", "valor": "-1"}, {"modo": "definir", "valor": "-1"},
                  {"modo": "x", "valor": "1"}, {"modo": "somar", "valor": "abc"}):
            self.assertContains(self.client.post(f"/metas/{m.pk}/progresso/", d, follow=True), "Valor não salvo", msg_prefix=str(d))
        m.refresh_from_db()
        self.assertEqual(m.atual, 1)

    def test_meta_ligada_soma_investimentos(self):
        m = self.meta(unidade="R$", alvo=Decimal("100"), atual=Decimal("5"))
        m.investimentos.add(self.inv("pessoal", "10"), self.inv("casal", "15"))
        self.assertEqual((m.atual_efetivo(), m.progresso()), (Decimal("25"), 25))
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(f"/metas/{m.pk}/progresso/", {"modo": "somar", "valor": "1"}).status_code, 400)

    def test_meta_casal_nao_soma_investimento_pessoal(self):
        m = self.meta(unidade="R$", alvo=Decimal("100"), visibilidade="pessoal")
        m.investimentos.add(self.inv("pessoal", "40", "SegredoA"), self.inv("casal", "10", "Comum"))
        self.assertEqual(m.atual_efetivo(), 50)
        m.visibilidade = "casal"
        m.save()
        self.client.force_login(self.b)
        r = self.client.get("/metas/?aba=casal")
        self.assertContains(r, "ligada a: Comum")
        self.assertNotContains(r, "SegredoA")
        self.assertEqual(Meta.objects.get().atual_efetivo(), 10)
        self.client.force_login(self.a)
        self.assertNotContains(self.client.get("/metas/?aba=casal"), "SegredoA")

    def test_investimento_vira_pessoal_depois_sai_da_soma(self):
        m = self.meta(unidade="R$", alvo=Decimal("100"), visibilidade="casal")
        i = self.inv("casal", "30")
        m.investimentos.add(i)
        i.visibilidade = "pessoal"
        i.save()
        self.assertEqual(m.atual_efetivo(), 0)

    def test_form_descarta_ligacao_nao_elegivel(self):
        pessoal, casal = self.inv("pessoal", "40"), self.inv("casal", "10")
        self.client.force_login(self.a)
        self.client.post("/metas/nova/", {"titulo": "R", "alvo": "100", "unidade": "R$", "visibilidade": "casal",
                                          "investimentos": [pessoal.pk, casal.pk]})
        self.assertEqual(list(Meta.objects.get().investimentos.all()), [casal])

    def test_form_so_oferece_elegiveis_e_so_com_reais(self):
        self.inv("pessoal", "40", "SegredoA")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get("/metas/nova/"), "SegredoA")
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/metas/nova/"), "SegredoA")
        self.client.post("/metas/nova/", {"titulo": "L", "alvo": "12", "unidade": "livros", "investimentos": [Investimento.objects.get().pk]})
        self.assertFalse(Meta.objects.get().investimentos.exists())

    def test_alvo_invalido(self):
        self.client.force_login(self.a)
        for alvo in ("0", "-5"):
            self.client.post("/metas/nova/", {"titulo": "x", "alvo": alvo, "unidade": "u"})
        self.assertFalse(Meta.objects.exists())

    def test_concluir_move_para_concluidas(self):
        m = self.meta(titulo="Feita")
        self.client.force_login(self.a)
        self.client.post(f"/metas/{m.pk}/concluir/")
        self.assertNotContains(self.client.get("/metas/"), "Feita")
        self.assertContains(self.client.get("/metas/?concluidas=1"), "Feita")

    def test_reabrir_volta_para_a_lista_ativa(self):
        m = self.meta(titulo="Feita", concluida_em=timezone.now())
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/metas/?concluidas=1"), "reabrir")
        self.client.post(f"/metas/{m.pk}/reabrir/")
        self.assertContains(self.client.get("/metas/"), "Feita")

    def test_b_atualiza_progresso_de_meta_casal_mas_nao_muda_visibilidade(self):
        m = self.meta(visibilidade="casal")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(f"/metas/{m.pk}/editar/"), 'name="visibilidade"')
        self.assertEqual(self.client.post(f"/metas/{m.pk}/progresso/", {"modo": "definir", "valor": "4"}).status_code, 302)
        self.client.post(f"/metas/{m.pk}/editar/", {"titulo": "m", "alvo": "10", "unidade": "u", "visibilidade": "pessoal"})
        m.refresh_from_db()
        self.assertEqual((m.atual, m.visibilidade), (4, "casal"))
