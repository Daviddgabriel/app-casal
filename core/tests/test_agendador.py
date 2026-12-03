import json
from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from contas_pagar.models import ContaPagar
from core.agendador import rodar_uma_vez
from core.models import InscricaoPush
from lembretes import push
from lembretes.models import Lembrete

User = get_user_model()


class Agendador(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12)
        self.b = User.objects.create_user("b", password="x" * 12)
        self.agora = timezone.now()
        self.enviados = []
        p = mock.patch("lembretes.push.enviar", side_effect=lambda u, t: self.enviados.append((u, t)) or 0)
        p.start()
        self.addCleanup(p.stop)

    def lembrete(self, dono, vis, **kw):
        return Lembrete.objects.create(dono=dono, visibilidade=vis, titulo=kw.pop("titulo", "x"),
                                       quando=kw.pop("quando", self.agora - timedelta(minutes=1)), **kw)

    def test_lembrete_casal_avisa_os_dois_uma_vez(self):
        self.lembrete(self.a, "casal")
        rodar_uma_vez(self.agora)
        rodar_uma_vez(self.agora)
        self.assertEqual(sorted(u.username for u, _ in self.enviados), ["a", "b"])

    def test_texto_do_push_e_generico(self):
        self.lembrete(self.a, "pessoal", titulo="Segredo", quando=self.agora)
        rodar_uma_vez(self.agora)
        self.assertEqual(self.enviados, [(self.a, "Você tem um lembrete")])

    def test_pessoal_so_avisa_o_dono_e_marca_notificado(self):
        l = self.lembrete(self.b, "pessoal")
        rodar_uma_vez(self.agora)
        self.assertEqual([u for u, _ in self.enviados], [self.b])
        l.refresh_from_db()
        self.assertIsNotNone(l.notificado_em)

    def test_ignora_concluido_e_futuro(self):
        self.lembrete(self.a, "casal", concluido_em=self.agora)
        self.lembrete(self.a, "casal", quando=self.agora + timedelta(hours=1))
        rodar_uma_vez(self.agora)
        self.assertEqual(self.enviados, [])

    def test_conta_vencendo_avisa_uma_vez(self):
        hoje = timezone.localdate(self.agora)
        c = ContaPagar.objects.create(dono=self.a, visibilidade="pessoal", descricao="Luz", valor=10,
                                      vencimento=hoje + timedelta(days=1))
        ContaPagar.objects.create(dono=self.a, visibilidade="pessoal", descricao="Longe", valor=10,
                                  vencimento=hoje + timedelta(days=30))
        rodar_uma_vez(self.agora)
        rodar_uma_vez(self.agora)
        self.assertEqual(self.enviados, [(self.a, "Você tem uma conta vencendo")])
        c.refresh_from_db()
        self.assertIsNotNone(c.aviso_enviado_em)

    def test_conta_casa_avisa_os_dois(self):
        ContaPagar.objects.create(dono=self.a, visibilidade="casa", descricao="Luz", valor=10,
                                  vencimento=timezone.localdate(self.agora))
        rodar_uma_vez(self.agora)
        self.assertEqual(sorted(u.username for u, _ in self.enviados), ["a", "b"])


class Enviar(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12)
        InscricaoPush.objects.create(usuario=self.a, endpoint="https://p/1", p256dh="k", auth="s")
        InscricaoPush.objects.create(usuario=self.a, endpoint="https://p/2", p256dh="k", auth="s")

    @override_settings(VAPID_PRIVATE_KEY="", VAPID_PUBLIC_KEY="")
    def test_sem_chaves_nao_quebra(self):
        with mock.patch("pywebpush.webpush") as w:
            self.assertEqual(push.enviar(self.a, "t"), 0)
        w.assert_not_called()

    @override_settings(VAPID_PRIVATE_KEY="priv", VAPID_PUBLIC_KEY="pub", VAPID_EMAIL="e@x.com")
    def test_envia_e_apaga_inscricao_morta(self):
        from pywebpush import WebPushException
        morta = WebPushException("gone", response=mock.Mock(status_code=410))
        with mock.patch("pywebpush.webpush", side_effect=[None, morta]) as w:
            self.assertEqual(push.enviar(self.a, "Você tem um lembrete"), 1)
        self.assertEqual(w.call_count, 2)
        self.assertEqual(InscricaoPush.objects.count(), 1)
        self.assertNotIn("Segredo", w.call_args.kwargs["data"])


class Inscrever(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", password="x" * 12)
        self.b = User.objects.create_user("b", password="x" * 12)
        self.corpo = json.dumps({"endpoint": "https://p/1", "keys": {"p256dh": "k", "auth": "s"}})

    def post(self, url):
        return self.client.post(url, self.corpo, content_type="application/json")

    def test_exige_login(self):
        self.assertEqual(self.post("/push/inscrever/").status_code, 302)

    def test_inscreve_reatribui_e_remove(self):
        self.client.force_login(self.a)
        self.assertEqual(self.post("/push/inscrever/").status_code, 200)
        self.client.force_login(self.b)
        self.post("/push/inscrever/")
        i = InscricaoPush.objects.get()
        self.assertEqual(i.usuario, self.b)
        self.post("/push/remover/")
        self.assertEqual(InscricaoPush.objects.count(), 0)

    def test_csrf(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.a)
        r = c.post("/push/inscrever/", self.corpo, content_type="application/json")
        self.assertEqual(r.status_code, 403)

    def test_json_invalido_da_400(self):
        self.client.force_login(self.a)
        r = self.client.post("/push/inscrever/", "{}", content_type="application/json")
        self.assertEqual(r.status_code, 400)
