from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from core.testes_privacidade import PrivacidadeMixin
from lembretes.models import Lembrete
from lembretes.regras import marcar_feito, proxima

SP = ZoneInfo("America/Sao_Paulo")


def dt(a, m, d, h=0):
    return datetime(a, m, d, h, tzinfo=SP)


class Proxima(SimpleTestCase):
    def test_mensal_dia_31_vai_para_ultimo_dia(self):
        self.assertEqual(proxima(dt(2027, 1, 31, 9), "mensal"), dt(2027, 2, 28, 9))
        self.assertEqual(proxima(dt(2028, 1, 31, 9), "mensal"), dt(2028, 2, 29, 9))

    def test_mensal_dezembro_vira_o_ano(self):
        self.assertEqual(proxima(dt(2026, 12, 15, 9), "mensal"), dt(2027, 1, 15, 9))

    def test_diaria_e_semanal(self):
        self.assertEqual(proxima(dt(2026, 12, 3, 7), "diaria"), dt(2026, 12, 4, 7))
        self.assertEqual(proxima(dt(2026, 12, 3, 7), "semanal"), dt(2026, 12, 10, 7))


class Regras(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="B")

    def criar(self, dono, visibilidade, **kw):
        kw.setdefault("quando", timezone.now() + timedelta(days=5))
        return Lembrete.objects.create(dono=dono, visibilidade=visibilidade, titulo="x", **kw)

    def test_casal_um_marca_vale_para_os_dois(self):
        l = self.criar(self.a, "casal")
        marcar_feito(l, self.b)
        self.assertIsNotNone(l.concluido_em)

    def test_precisa_dos_dois(self):
        l = self.criar(self.a, "casa", precisa_dos_dois=True)
        marcar_feito(l, self.a)
        self.assertIsNone(l.concluido_em)
        marcar_feito(l, self.b)
        self.assertIsNotNone(l.concluido_em)

    def test_repeticao_semanal_avanca_e_reabre(self):
        l = self.criar(self.a, "pessoal", repeticao="semanal", quando=dt(2026, 12, 3, 7))
        marcar_feito(l, self.a)
        self.assertEqual((l.quando, l.concluido_em), (dt(2026, 12, 10, 7), None))

    def test_mesmo_usuario_duas_vezes_nao_conclui(self):
        l = self.criar(self.a, "casa", precisa_dos_dois=True)
        marcar_feito(l, self.a)
        marcar_feito(l, self.a)
        self.assertIsNone(l.concluido_em)

    def test_mensal_noite_em_sp_apos_reload_usa_dia_local(self):
        # 30/01 22:00 SP = 31/01 01:00 UTC; mensal de 30/01 deve dar 28/02 22:00 SP
        l = self.criar(self.a, "pessoal", repeticao="mensal", quando=dt(2027, 1, 30, 22))
        l.refresh_from_db()
        marcar_feito(l, self.a)
        self.assertEqual(l.quando.astimezone(SP), dt(2027, 2, 28, 22))

    def test_mensal_dia_31_noite_apos_reload(self):
        l = self.criar(self.a, "pessoal", repeticao="mensal", quando=dt(2027, 1, 31, 22))
        l.refresh_from_db()
        marcar_feito(l, self.a)
        self.assertEqual(l.quando.astimezone(SP), dt(2027, 2, 28, 22))

    def test_repeticao_com_dois_zera_partes_e_notificado(self):
        l = self.criar(self.a, "casa", precisa_dos_dois=True, repeticao="diaria", notificado_em=timezone.now())
        marcar_feito(l, self.a)
        marcar_feito(l, self.b)
        l.refresh_from_db()
        self.assertEqual((l.partes.count(), l.notificado_em, l.concluido_em), (0, None, None))


class LembretePrivacidade(PrivacidadeMixin, TestCase):
    url_lista = "/lembretes/"

    def criar(self, dono, visibilidade, **kw):
        kw.setdefault("quando", timezone.now() + timedelta(hours=1))
        return Lembrete.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}", **kw)

    def urls_do_objeto(self, obj):
        return [("get", f"/lembretes/{obj.pk}/editar/"), ("post", f"/lembretes/{obj.pk}/editar/"),
                ("post", f"/lembretes/{obj.pk}/apagar/"), ("post", f"/lembretes/{obj.pk}/feito/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/lembretes/{obj.pk}/apagar/"

    def test_apagar_get_405_e_dono_apaga(self):
        l = self.criar(self.a, "casal")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.url_apagar(l)).status_code, 405)
        self.assertRedirects(self.client.post(self.url_apagar(l)), "/lembretes/")
        self.assertFalse(Lembrete.objects.exists())

    def test_feito_get_405_e_b_conclui_casal(self):
        l = self.criar(self.a, "casal")
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(f"/lembretes/{l.pk}/feito/").status_code, 405)
        self.assertRedirects(self.client.post(f"/lembretes/{l.pk}/feito/"), "/lembretes/")
        l.refresh_from_db()
        self.assertIsNotNone(l.concluido_em)

    def test_grupos_hoje_amanha_proximos_atrasados(self):
        agora = dt(2026, 12, 3, 10)  # "agora" congelado: nada depende da hora em que o teste roda
        for t, q in [("L-hoje", dt(2026, 12, 3, 18)), ("L-amanha", dt(2026, 12, 4, 9)),
                     ("L-depois", dt(2026, 12, 5, 9)), ("L-atraso", dt(2026, 12, 3, 8))]:
            Lembrete.objects.create(dono=self.a, visibilidade="casa", titulo=t, quando=q)
        self.client.force_login(self.a)
        with mock.patch("django.utils.timezone.now", return_value=agora):
            r = self.client.get("/lembretes/")
        onde = {l.titulo: g for g, ls in r.context["grupos"] for l in ls}
        self.assertEqual(onde, {"L-hoje": "Hoje", "L-amanha": "Amanhã",
                                "L-depois": "Próximos dias", "L-atraso": "Atrasados"})

    def test_concluidos_so_com_parametro(self):
        self.criar(self.a, "casal", concluido_em=timezone.now())
        self.client.force_login(self.a)
        self.assertNotContains(self.client.get("/lembretes/"), "segredo-casal")
        self.assertContains(self.client.get("/lembretes/?concluidos=1"), "segredo-casal")

    def test_precisa_dos_dois_em_pessoal_da_erro(self):
        self.client.force_login(self.a)
        r = self.client.post("/lembretes/novo/", {"titulo": "x", "quando": "2026-12-10T09:00", "repeticao": "nenhuma",
                                                  "visibilidade": "pessoal", "precisa_dos_dois": "on"})
        self.assertContains(r, "Só vale para lembretes do casal ou da casa.")
        self.assertFalse(Lembrete.objects.exists())

    def test_criar_e_status_um_feito_falta_o_outro(self):
        self.client.force_login(self.a)
        r = self.client.post("/lembretes/novo/", {"titulo": "x", "quando": "2026-12-10T09:00", "repeticao": "semanal",
                                                  "visibilidade": "casa", "precisa_dos_dois": "on"})
        self.assertRedirects(r, "/lembretes/")
        l = Lembrete.objects.get()
        self.assertEqual((l.dono, l.repeticao, l.quando), (self.a, "semanal", dt(2026, 12, 10, 9)))
        self.client.post(f"/lembretes/{l.pk}/feito/")
        self.assertContains(self.client.get("/lembretes/"), "A feito, falta B")

    def test_b_nao_muda_visibilidade(self):
        l = self.criar(self.a, "casal")
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(f"/lembretes/{l.pk}/editar/"), 'name="visibilidade"')
        self.client.post(f"/lembretes/{l.pk}/editar/", {"titulo": "y", "quando": "2026-12-10T09:00",
                                                         "repeticao": "nenhuma", "visibilidade": "pessoal"})
        l.refresh_from_db()
        self.assertEqual((l.titulo, l.visibilidade), ("y", "casal"))
