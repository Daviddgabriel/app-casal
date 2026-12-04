from datetime import date, datetime, time, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.utils import timezone

from agenda.models import Compromisso
from core.agendador import rodar_uma_vez
from core.testes_privacidade import PrivacidadeMixin

SP = ZoneInfo("America/Sao_Paulo")


class CompromissoPrivacidade(PrivacidadeMixin, TestCase):
    def criar(self, dono, visibilidade):
        return Compromisso.objects.create(dono=dono, visibilidade=visibilidade, titulo=f"segredo-{visibilidade}", data=date(2026, 12, 3))

    def urls_do_objeto(self, obj):
        return [("get", f"/agenda/{obj.pk}/editar/"), ("post", f"/agenda/{obj.pk}/editar/"),
                ("post", f"/agenda/{obj.pk}/apagar/")]

    def texto(self, obj):
        return obj.titulo

    def url_apagar(self, obj):
        return f"/agenda/{obj.pk}/apagar/"

    @property
    def url_lista(self):
        return "/agenda/?semana=2026-12-03"


class Agenda(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12, first_name="A")
        self.b = User.objects.create_user("b", password="x" * 12, first_name="B")

    def criar(self, **kw):
        kw = {"dono": self.a, "visibilidade": "casal", "titulo": "Dentista", "data": date(2026, 12, 10), "hora": time(15, 30), **kw}
        return Compromisso.objects.create(**kw)

    def test_agendador_avisa_uma_vez_quem_vai(self):
        c = self.criar(quem_vai="outro", aviso_min=15)
        agora = c.aviso_em + timedelta(minutes=1)
        with mock.patch("core.agendador.push.enviar") as env:
            rodar_uma_vez(agora)
            rodar_uma_vez(agora)
        env.assert_called_once_with(self.b, "Você tem um compromisso")

    def test_editar_horario_rearma_aviso(self):
        c = self.criar(aviso_min=15)
        Compromisso.objects.filter(pk=c.pk).update(avisado_em=timezone.now())
        c = Compromisso.objects.get(pk=c.pk)
        c.titulo = "Outro"
        c.save()
        self.assertIsNotNone(Compromisso.objects.get(pk=c.pk).avisado_em)  # título não rearma
        c.hora = time(16, 0)
        c.save()
        self.assertIsNone(Compromisso.objects.get(pk=c.pk).avisado_em)

    def test_toda_edicao_liga_google_pendente(self):
        c = self.criar()
        Compromisso.objects.filter(pk=c.pk).update(google_pendente=False)
        c = Compromisso.objects.get(pk=c.pk)
        c.local = "Centro"
        c.save()
        self.assertTrue(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_nao_avisa_se_ja_comecou(self):
        c = self.criar(data=date(2020, 1, 1), aviso_min=15)
        with mock.patch("core.agendador.push.enviar") as env:
            rodar_uma_vez(timezone.now())
        env.assert_not_called()
        self.assertIsNotNone(Compromisso.objects.get(pk=c.pk).avisado_em)

    def test_semana_fora_do_calendario_nao_quebra(self):
        self.client.force_login(self.a)
        for s in ("0001-01-01", "9999-12-31", "lixo"):
            self.assertEqual(self.client.get(f"/agenda/?semana={s}").status_code, 200, s)

    def test_dia_inteiro_aviso_base_8h(self):
        c = self.criar(hora=None, aviso_min=60)
        self.assertEqual(c.aviso_em, datetime(2026, 12, 10, 7, 0, tzinfo=SP))

    def test_semana_virada_de_ano(self):
        self.criar(titulo="Virada", data=date(2026, 12, 31), hora=time(23, 30))
        self.client.force_login(self.a)
        r = self.client.get("/agenda/?semana=2026-12-31")
        self.assertContains(r, "Virada")
        self.assertContains(r, "Quinta, 31/12/2026")
        # 01/01/2027 é sexta: a mesma semana seg–dom (28/12 a 03/01) segue mostrando a coluna de 31/12
        self.assertContains(self.client.get("/agenda/?semana=2027-01-01"), "Quinta, 31/12/2026")
        self.assertNotContains(self.client.get("/agenda/?semana=2027-01-04"), "Virada")

    def test_pessoal_vai_so_o_dono(self):
        from agenda.regras import destinatarios
        self.assertEqual(destinatarios(self.criar(visibilidade="pessoal", quem_vai="outro")), [self.a])

    def test_inicio_mostra_compromissos_de_hoje(self):
        self.criar(titulo="Reunião de hoje", data=timezone.localdate())
        self.criar(titulo="Amanhã", data=timezone.localdate() + timedelta(days=1))
        self.client.force_login(self.b)
        r = self.client.get("/")
        self.assertContains(r, "Reunião de hoje")
        self.assertNotContains(r, "Amanhã")
