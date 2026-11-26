from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient


class InteroperabilidadAdaptadoresTest(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        call_command("seed_data")

    def setUp(self) -> None:
        cache.clear()

    def _cliente_ciudadano(self) -> APIClient:
        client = APIClient()
        resp = client.post(
            "/api/v1/auth/login/",
            {"email": "ciudadano@tramites.ve", "password": "TramitesVE2026*"},
            format="json",
        )
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.json()['access']}")
        return client

    def test_consulta_entes_saime_seniat_saren(self) -> None:
        client = self._cliente_ciudadano()

        for ente in ("SAIME", "SENIAT", "SAREN"):
            resp = client.post(
                "/api/v1/interoperabilidad/consultar/",
                {"ente_siglas": ente},
                format="json",
            )
            self.assertEqual(resp.status_code, 200, resp.content)
            self.assertTrue(resp.json()["resultado"]["verificado"])
            self.assertTrue(resp.json()["resultado"]["vigente"])

        # Ente sin interoperabilidad automática habilitada devuelve 400
        resp_mincyt = client.post(
            "/api/v1/interoperabilidad/consultar/",
            {"ente_siglas": "MINCYT"},
            format="json",
        )
        self.assertEqual(resp_mincyt.status_code, 400)
