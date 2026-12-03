from django.test import TestCase


class SaudeTest(TestCase):
    def test_pagina_de_login_responde(self):
        r = self.client.get("/entrar/")
        self.assertEqual(r.status_code, 200)
