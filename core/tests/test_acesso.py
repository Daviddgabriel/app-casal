from django.contrib.auth import get_user_model
from django.apps import apps
from django.db import connection, models
from django.http import Http404
from django.test import TestCase

from core.acesso import obter_do_dono, obter_visivel, visiveis
from core.models import Conteudo, Visibilidade

User = get_user_model()


_Item = None


def item_model():
    """Modelo só de teste (sem migration), criado na 1a chamada: definido no import ele
    entraria no syncdb do banco de teste antes de auth_user. isolate_apps não serve:
    o registro isolado não enxerga auth.User para a FK."""
    global _Item
    if _Item is None:

        class Item(Conteudo):
            class Meta:
                app_label = "core"

        _Item = Item
    return _Item


class AcessoTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Item = item_model()
        with connection.schema_editor() as ed:
            ed.create_model(cls.Item)  # desfeito sozinho pelo rollback da classe

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        # Tabela já sumiu; tirar o modelo do registro, senão deletar User em outros
        # testes consulta core_item.
        global _Item
        apps.all_models["core"].pop("item", None)
        apps.clear_cache()
        _Item = None

    def setUp(self):
        Item = self.Item
        self.a = User.objects.create_user("a", password="x" * 12)
        self.b = User.objects.create_user("b", password="x" * 12)
        self.itens = {v: Item.objects.create(dono=self.a, visibilidade=v) for v in ("pessoal", "casal", "casa")}

    def test_visibilidades(self):
        self.assertEqual([v.value for v in Visibilidade], ["pessoal", "casal", "casa"])

    def test_dono_ve_tudo(self):
        self.assertEqual(visiveis(self.Item.objects.all(), self.a).count(), 3)

    def test_outro_nao_ve_pessoal(self):
        qs = visiveis(self.Item.objects.all(), self.b)
        self.assertEqual(set(qs.values_list("visibilidade", flat=True)), {"casal", "casa"})

    def test_obter_visivel_404_no_pessoal_do_outro(self):
        pk = self.itens["pessoal"].pk
        with self.assertRaises(Http404):
            obter_visivel(self.Item.objects.all(), self.b, pk=pk)
        self.assertEqual(obter_visivel(self.Item.objects.all(), self.a, pk=pk).pk, pk)
        self.assertEqual(obter_visivel(self.Item.objects.all(), self.b, pk=self.itens["casal"].pk).pk, self.itens["casal"].pk)

    def test_obter_do_dono_so_dono(self):
        pk = self.itens["casa"].pk
        with self.assertRaises(Http404):
            obter_do_dono(self.Item.objects.all(), self.b, pk=pk)
        self.assertEqual(obter_do_dono(self.Item.objects.all(), self.a, pk=pk).pk, pk)
