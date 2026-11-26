from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.instituciones.models import Institucion


class InstitucionesYSedesTest(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        call_command("seed_data")

    def test_listar_instituciones_base_y_sedes(self) -> None:
        client = APIClient()

        resp_tipos = client.get("/api/v1/instituciones/tipos-entidad/")
        self.assertEqual(resp_tipos.status_code, 200)
        codigos = {t["codigo"] for t in resp_tipos.json()}
        self.assertTrue({"IDENTIFICACION", "TRIBUTARIO", "REGISTRO_NOTARIA"}.issubset(codigos))

        resp_inst = client.get("/api/v1/instituciones/?interoperable=true")
        self.assertEqual(resp_inst.status_code, 200)
        siglas = {i["siglas"] for i in resp_inst.json()}
        self.assertEqual(siglas, {"SAIME", "SAREN", "SENIAT"})

        saime = Institucion.objects.get(siglas="SAIME")
        resp_sedes = client.get(f"/api/v1/instituciones/{saime.id}/sedes/")
        self.assertEqual(resp_sedes.status_code, 200)
        self.assertGreaterEqual(len(resp_sedes.json()), 2)
