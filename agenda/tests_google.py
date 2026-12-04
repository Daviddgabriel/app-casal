from datetime import date, time
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from agenda.google import sincronizar_pendentes
from agenda.models import Compromisso, ContaGoogle, EventoGoogle

CONF = override_settings(GOOGLE_CLIENT_ID="cid", GOOGLE_CLIENT_SECRET="csec")


def resp(status=200, corpo=None):
    r = mock.Mock(status_code=status)
    r.json.return_value = corpo if corpo is not None else {}
    r.raise_for_status.side_effect = None if status < 400 else RuntimeError(status)
    return r


class FalsoGoogle:
    """Troca requests.post (token) e requests.request (API) por respostas fixas; guarda as chamadas."""

    def __init__(self, token=None):
        self.chamadas = []
        self.token = token or resp(200, {"access_token": "at"})
        self.n = 0

    def post(self, url, **kw):
        return self.token

    def request(self, metodo, url, **kw):
        self.chamadas.append((metodo, url.replace("https://www.googleapis.com/calendar/v3", ""), kw.get("json")))
        self.n += 1
        if metodo == "DELETE":
            return resp(204)
        if url.endswith("/calendars"):
            return resp(200, {"id": f"ag{self.n}"})
        return resp(200, {"id": f"ev{self.n}"})

    def __enter__(self):
        self.ps = [mock.patch("agenda.google.requests.post", self.post), mock.patch("agenda.google.requests.request", self.request)]
        for p in self.ps:
            p.start()
        return self

    def __exit__(self, *a):
        for p in self.ps:
            p.stop()

    def de(self, metodo):
        return [c for c in self.chamadas if c[0] == metodo]


@CONF
class Google(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user("a", password="x" * 12)
        self.b = User.objects.create_user("b", password="x" * 12)

    def conta(self, u, **kw):
        return ContaGoogle.objects.create(usuario=u, refresh_token="rt", **kw)

    def criar(self, **kw):
        kw = {"dono": self.a, "visibilidade": "casal", "titulo": "Dentista", "data": date(2026, 12, 10),
              "hora": time(15, 30), "local": "Centro", "quem_vai": "ambos", **kw}
        return Compromisso.objects.create(**kw)

    @override_settings(GOOGLE_CLIENT_ID="id", GOOGLE_CLIENT_SECRET="segredo")
    def test_dica_de_conectar_pelo_pc_so_fora_do_localhost(self):
        self.client.force_login(self.a)
        dica = "conecte pelo navegador do computador"
        self.assertContains(self.client.get("/agenda/google/", HTTP_HOST="192.168.15.46:8090"), dica)
        self.assertNotContains(self.client.get("/agenda/google/", HTTP_HOST="localhost:8090"), dica)
        self.assertNotContains(self.client.get("/agenda/google/", HTTP_HOST="192.168.15.46:8090", HTTP_X_FORWARDED_PROTO="https"), dica)

    def test_conectar_redireciona_para_google_com_escopo_e_state(self):
        self.client.force_login(self.a)
        r = self.client.get("/agenda/google/conectar/")
        self.assertEqual(r.status_code, 302)
        u = urlparse(r["Location"])
        q = parse_qs(u.query)
        self.assertEqual(u.netloc + u.path, "accounts.google.com/o/oauth2/v2/auth")
        self.assertEqual(q["scope"], ["https://www.googleapis.com/auth/calendar.app.created"])
        self.assertEqual((q["access_type"], q["prompt"]), (["offline"], ["consent"]))
        self.assertEqual(q["state"], [self.client.session["google_state"]])
        self.assertTrue(q["redirect_uri"][0].endswith("/agenda/google/retorno/"))

    def test_retorno_com_state_errado_400(self):
        self.client.force_login(self.a)
        self.client.get("/agenda/google/conectar/")
        self.assertEqual(self.client.get("/agenda/google/retorno/?code=c&state=errado").status_code, 400)
        self.assertEqual(self.client.get("/agenda/google/retorno/?code=c").status_code, 400)
        self.assertFalse(ContaGoogle.objects.exists())

    def test_retorno_guarda_refresh_token_so_para_quem_logou(self):
        self.client.force_login(self.a)
        self.client.get("/agenda/google/conectar/")
        st = self.client.session["google_state"]
        self.conta(self.a, erro="antigo")
        with FalsoGoogle(resp(200, {"access_token": "at", "refresh_token": "novo"})):
            r = self.client.get(f"/agenda/google/retorno/?code=c&state={st}")
        self.assertEqual(r.status_code, 302)
        c = ContaGoogle.objects.get()
        self.assertEqual((c.usuario, c.refresh_token, c.erro), (self.a, "novo", ""))

    def test_desconectar_apaga_conta_e_eventos_sem_chamar_o_google(self):
        c = self.criar()
        self.conta(self.a)
        EventoGoogle.objects.create(compromisso=c, usuario=self.a, google_id="x")
        self.client.force_login(self.a)
        with FalsoGoogle() as g:
            self.client.post("/agenda/google/desconectar/")
        self.assertEqual((ContaGoogle.objects.count(), EventoGoogle.objects.count(), g.chamadas), (0, 0, []))

    def test_agenda_tem_link_do_google_no_topo(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/agenda/"), 'href="/agenda/google/"')

    def test_tela_mostra_estados(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.get("/agenda/google/"), "Conectar")
        self.conta(self.a, erro="O Google recusou o acesso. Conecte de novo.")
        self.assertContains(self.client.get("/agenda/google/"), "O Google recusou o acesso")
        with override_settings(GOOGLE_CLIENT_ID=""):
            self.assertContains(self.client.get("/agenda/google/"), "não configurado")

    def test_cria_evento_para_quem_vai_e_cria_agenda_DD_uma_vez(self):
        self.conta(self.a)
        self.conta(self.b)
        c = self.criar()
        with FalsoGoogle() as g:
            sincronizar_pendentes()
            sincronizar_pendentes()
        cals = [x for x in g.de("POST") if x[1] == "/calendars"]
        self.assertEqual(len(cals), 2)
        self.assertEqual(cals[0][2]["summary"], "D&D")
        self.assertEqual(len([x for x in g.de("POST") if x[1].endswith("/events")]), 2)
        self.assertEqual(EventoGoogle.objects.filter(compromisso=c).count(), 2)
        self.assertFalse(Compromisso.objects.get(pk=c.pk).google_pendente)
        self.assertTrue(ContaGoogle.objects.get(usuario=self.a).agenda_id)

    def test_corpo_do_evento_com_hora(self):
        self.conta(self.a, agenda_id="ag")
        self.criar(quem_vai="dono", aviso_min=15)
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        corpo = g.de("POST")[0][2]
        self.assertEqual(corpo, {
            "summary": "Dentista", "location": "Centro",
            "start": {"dateTime": "2026-12-10T15:30:00", "timeZone": "America/Sao_Paulo"},
            "end": {"dateTime": "2026-12-10T16:30:00", "timeZone": "America/Sao_Paulo"},
            "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 15}]}})

    def test_dia_inteiro_e_sem_aviso_viram_campos_do_google(self):
        self.conta(self.a, agenda_id="ag")
        self.criar(quem_vai="dono", hora=None, aviso_min=None, data=date(2026, 12, 31))
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        corpo = g.de("POST")[0][2]
        self.assertEqual((corpo["start"], corpo["end"]), ({"date": "2026-12-31"}, {"date": "2027-01-01"}))
        self.assertEqual(corpo["reminders"], {"useDefault": False, "overrides": []})

    def test_editar_atualiza_e_tirar_alguem_apaga_dele(self):
        self.conta(self.a, agenda_id="aga")
        self.conta(self.b, agenda_id="agb")
        c = self.criar()
        with FalsoGoogle():
            sincronizar_pendentes()
        ea = EventoGoogle.objects.get(compromisso=c, usuario=self.a).google_id
        eb = EventoGoogle.objects.get(compromisso=c, usuario=self.b).google_id
        c.quem_vai = "dono"
        c.titulo = "Novo"
        c.save()
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        self.assertEqual([x[:2] for x in g.de("PATCH")], [("PATCH", f"/calendars/aga/events/{ea}")])
        self.assertEqual(g.de("PATCH")[0][2]["summary"], "Novo")
        self.assertEqual([x[:2] for x in g.de("DELETE")], [("DELETE", f"/calendars/agb/events/{eb}")])
        self.assertEqual(list(EventoGoogle.objects.values_list("usuario", flat=True)), [self.a.pk])
        self.assertFalse(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_apagar_compromisso_apaga_no_google(self):
        self.conta(self.a, agenda_id="aga")
        c = self.criar(quem_vai="dono")
        with FalsoGoogle():
            sincronizar_pendentes()
        eid = EventoGoogle.objects.get().google_id
        c.delete()
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        self.assertEqual([x[:2] for x in g.chamadas], [("DELETE", f"/calendars/aga/events/{eid}")])
        self.assertFalse(EventoGoogle.objects.exists())

    def test_edicao_durante_o_envio_continua_pendente(self):
        self.conta(self.a, agenda_id="ag")
        c = self.criar(quem_vai="dono")
        falso = FalsoGoogle()
        orig = falso.request

        def req(metodo, url, **kw):
            Compromisso.objects.get(pk=c.pk).save()  # alguém edita enquanto o Google responde
            return orig(metodo, url, **kw)
        falso.request = req
        with falso:
            sincronizar_pendentes()
        self.assertTrue(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_agenda_apagada_no_google_e_recriada(self):
        self.conta(self.a, agenda_id="velha")
        self.criar(quem_vai="dono")
        falso = FalsoGoogle()
        orig = falso.request

        def req(metodo, url, **kw):
            if "/calendars/velha/" in url:
                falso.chamadas.append((metodo, url, None))
                return resp(404)
            return orig(metodo, url, **kw)
        falso.request = req
        with falso:
            sincronizar_pendentes()
        self.assertTrue(EventoGoogle.objects.exists())
        self.assertNotEqual(ContaGoogle.objects.get().agenda_id, "velha")

    def test_token_revogado_marca_erro_e_nao_cai(self):
        self.conta(self.a)
        c = self.criar(quem_vai="dono")
        with FalsoGoogle(resp(400, {"error": "invalid_grant"})):
            sincronizar_pendentes()
        self.assertTrue(ContaGoogle.objects.get().erro)
        self.assertTrue(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_401_na_api_marca_erro(self):
        self.conta(self.a, agenda_id="ag")
        self.criar(quem_vai="dono")
        falso = FalsoGoogle()
        falso.request = lambda *a, **k: resp(401)
        with falso:
            sincronizar_pendentes()
        self.assertTrue(ContaGoogle.objects.get().erro)

    def test_conta_com_erro_e_pulada_sem_chamar_o_google(self):
        self.conta(self.a, erro="x")
        c = self.criar(quem_vai="dono")
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        self.assertEqual(g.chamadas, [])
        self.assertTrue(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_rede_fora_nao_marca_erro_e_tenta_de_novo(self):
        import requests
        self.conta(self.a)
        c = self.criar(quem_vai="dono")
        with mock.patch("agenda.google.requests.post", side_effect=requests.ConnectionError):
            sincronizar_pendentes()
        self.assertEqual(ContaGoogle.objects.get().erro, "")
        self.assertTrue(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_erro_5xx_nao_marca_erro(self):
        self.conta(self.a, agenda_id="ag")
        c = self.criar(quem_vai="dono")
        falso = FalsoGoogle()
        falso.request = lambda *a, **k: resp(503)
        with falso:
            sincronizar_pendentes()
        self.assertEqual(ContaGoogle.objects.get().erro, "")
        self.assertTrue(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_rede_fora_chama_o_token_uma_vez_por_conta_na_rodada(self):
        import requests
        self.conta(self.a)
        self.conta(self.b)
        for i in range(4):
            self.criar(titulo=f"c{i}")
        with mock.patch("agenda.google.requests.post", side_effect=requests.Timeout) as post:
            sincronizar_pendentes()
        self.assertEqual(post.call_count, 2)
        self.assertEqual(Compromisso.objects.filter(google_pendente=True).count(), 4)

    def test_virar_pessoal_apaga_no_google_do_outro(self):
        self.conta(self.a, agenda_id="aga")
        self.conta(self.b, agenda_id="agb")
        c = self.criar()
        with FalsoGoogle():
            sincronizar_pendentes()
        eb = EventoGoogle.objects.get(compromisso=c, usuario=self.b).google_id
        c.visibilidade = "pessoal"
        c.save()
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        self.assertEqual([x[:2] for x in g.de("DELETE")], [("DELETE", f"/calendars/agb/events/{eb}")])
        self.assertFalse(EventoGoogle.objects.filter(usuario=self.b).exists())
        self.assertTrue(EventoGoogle.objects.filter(usuario=self.a).exists())

    def test_conectar_atras_de_proxy_https_gera_redirect_https(self):
        self.client.force_login(self.a)
        r = self.client.get("/agenda/google/conectar/", HTTP_X_FORWARDED_PROTO="https")
        self.assertTrue(parse_qs(urlparse(r["Location"]).query)["redirect_uri"][0].startswith("https://"))

    def test_usuario_nao_conectado_e_ignorado(self):
        self.conta(self.a, agenda_id="ag")
        c = self.criar()  # ambos, mas só A conectou
        with FalsoGoogle() as g:
            sincronizar_pendentes()
        self.assertEqual(len(g.de("POST")), 1)
        self.assertEqual(list(EventoGoogle.objects.values_list("usuario", flat=True)), [self.a.pk])
        self.assertFalse(Compromisso.objects.get(pk=c.pk).google_pendente)

    def test_sem_credenciais_nao_sincroniza(self):
        self.conta(self.a)
        self.criar()
        with override_settings(GOOGLE_CLIENT_ID=""), FalsoGoogle() as g:
            sincronizar_pendentes()
        self.assertEqual(g.chamadas, [])

    def test_agendador_nao_cai_se_a_sincronizacao_explode(self):
        from django.utils import timezone

        from core.agendador import rodar_uma_vez
        with mock.patch("core.agendador.sincronizar_pendentes", side_effect=RuntimeError):
            rodar_uma_vez(timezone.now())

    def test_agendador_chama_a_sincronizacao(self):
        from django.utils import timezone

        from core.agendador import rodar_uma_vez
        with mock.patch("core.agendador.sincronizar_pendentes") as s:
            rodar_uma_vez(timezone.now())
        s.assert_called_once_with()
