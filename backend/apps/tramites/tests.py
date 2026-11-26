from datetime import date, timedelta

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.instituciones.models import Sede
from apps.tramites.models import SolicitudTramite


class ModeloBaseTramitesVETest(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        call_command("seed_data")
        call_command("seed_data")

    def setUp(self) -> None:
        cache.clear()

    def _login(self, email: str) -> tuple[APIClient, dict]:
        client = APIClient()
        resp = client.post(
            "/api/v1/auth/login/",
            {"email": email, "password": "TramitesVE2026*"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {data['access']}")
        return client, data

    def _pdf_seguro(self, nombre: str = "recaudo.pdf") -> SimpleUploadedFile:
        contenido = b"%PDF-1.4\n%TramitesVE documento valido\n%%EOF"
        return SimpleUploadedFile(nombre, contenido, content_type="application/pdf")

    def test_identidad_unificada_y_roles_saime_saren_seniat(self) -> None:
        _, ciudadano = self._login("ciudadano@tramites.ve")
        self.assertEqual(ciudadano["usuario"]["rol_contexto"], "CIUDADANO")
        self.assertFalse(ciudadano["usuario"]["es_funcionario"])

        _, empresa = self._login("empresa@organizacion.ve")
        self.assertEqual(empresa["usuario"]["rol_contexto"], "ORGANIZACION")

        _, func_saren = self._login("funcionario.saren@saren.gob.ve")
        self.assertEqual(func_saren["usuario"]["rol_contexto"], "FUNCIONARIO")
        self.assertTrue(func_saren["usuario"]["es_funcionario"])
        self.assertEqual(func_saren["usuario"]["asignaciones"][0]["institucion"]["siglas"], "SAREN")

        _, func_seniat = self._login("funcionario.seniat@seniat.gob.ve")
        self.assertEqual(func_seniat["usuario"]["asignaciones"][0]["institucion"]["siglas"], "SENIAT")

    def test_flujo_completo_saren_seguridad_documental_y_tracking(self) -> None:
        cli_ciudadano, _ = self._login("ciudadano@tramites.ve")
        cli_saime, _ = self._login("funcionario.saime@saime.gob.ve")
        cli_saren, _ = self._login("funcionario.saren@saren.gob.ve")

        # 1. Evaluar reglas y aranceles de Protocolización de Título Universitario (SAREN)
        eval_resp = cli_ciudadano.post(
            "/api/v1/tramites/registro-titulo-universitario/evaluar/",
            {"respuestas": {"modalidad_saren": "habilitada"}},
            format="json",
        )
        self.assertEqual(eval_resp.status_code, 200)
        eval_data = eval_resp.json()
        self.assertEqual(len(eval_data["requisitos"]), 4)
        codigos_arancel = {c["codigo"] for c in eval_data["conceptos_pago"]}
        self.assertIn("TASA_REGISTRO_TITULO", codigos_arancel)
        self.assertIn("HABILITACION_SAREN_24H", codigos_arancel)

        # 2. Crear expediente en SAREN
        crear_resp = cli_ciudadano.post(
            "/api/v1/tramites/registro-titulo-universitario/solicitudes/",
            {"respuestas_reglas": {"modalidad_saren": "habilitada"}},
            format="json",
        )
        self.assertEqual(crear_resp.status_code, 201, crear_resp.content)
        solicitud_id = crear_resp.json()["id"]

        # 3. Validación automática con SAIME y SAREN (2 validados, 2 por subir)
        cruce_resp = cli_ciudadano.post(
            f"/api/v1/interoperabilidad/solicitudes/{solicitud_id}/cruzar/",
            format="json",
        )
        self.assertEqual(cruce_resp.status_code, 200, cruce_resp.content)
        self.assertEqual(cruce_resp.json()["exonerados_interoperabilidad"], 2)
        self.assertEqual(cruce_resp.json()["pendientes_por_adjuntar"], 2)

        detalle = cli_ciudadano.get(f"/api/v1/tramites/solicitudes/{solicitud_id}/").json()
        docs_pendientes = [d for d in detalle["documentos"] if d["estado"]["codigo"] == "PENDIENTE"]
        self.assertEqual(len(docs_pendientes), 2)

        # 4. Seguridad documental: rechaza magic bytes falsos y PDF con /JavaScript embebido
        fake_pdf = SimpleUploadedFile("fake.pdf", b"NOT_A_PDF", content_type="application/pdf")
        r_bad1 = cli_ciudadano.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
            {"requisito_id": docs_pendientes[0]["requisito_id"], "archivo": fake_pdf},
            format="multipart",
        )
        self.assertEqual(r_bad1.status_code, 400)

        xss_pdf = SimpleUploadedFile(
            "../../malicioso.pdf",
            b"%PDF-1.4\n1 0 obj << /JavaScript (alert(1)) >> endobj\n%%EOF",
            content_type="application/pdf",
        )
        r_bad2 = cli_ciudadano.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
            {"requisito_id": docs_pendientes[0]["requisito_id"], "archivo": xss_pdf},
            format="multipart",
        )
        self.assertEqual(r_bad2.status_code, 400)

        # 5. Subir los 2 recaudos válidos -> expediente pasa a EN_REVISION_DOCS
        for idx, doc in enumerate(docs_pendientes):
            up_resp = cli_ciudadano.post(
                f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
                {"requisito_id": doc["requisito_id"], "archivo": self._pdf_seguro(f"titulo_{idx}.pdf")},
                format="multipart",
            )
            self.assertEqual(up_resp.status_code, 200, up_resp.content)

        solicitud = SolicitudTramite.objects.get(id=solicitud_id)
        self.assertEqual(solicitud.estado_actual.codigo, "EN_REVISION_DOCS")

        # 6. Seguridad de descarga: dueño OK + código único (sin exponer algoritmo interno), SAREN OK, SAIME 403
        doc_id = docs_pendientes[0]["id"]
        dl_owner = cli_ciudadano.get(f"/api/v1/tramites/documentos/{doc_id}/descargar/")
        self.assertEqual(dl_owner.status_code, 200)
        self.assertTrue(dl_owner.headers.get("X-Document-Code"))
        self.assertIsNone(dl_owner.headers.get("X-Document-Algorithm"))
        dl_owner.close()

        dl_saren = cli_saren.get(f"/api/v1/tramites/documentos/{doc_id}/descargar/")
        self.assertEqual(dl_saren.status_code, 200)
        dl_saren.close()

        dl_saime = cli_saime.get(f"/api/v1/tramites/documentos/{doc_id}/descargar/")
        self.assertEqual(dl_saime.status_code, 403)

        # 7. Aislamiento en backoffice + rechazo -> OBSERVADA -> reemplazo -> aprobación -> PREVALIDADA_QR
        self.assertEqual(len(cli_saime.get("/api/v1/tramites/backoffice/solicitudes/").json()), 0)
        self.assertEqual(len(cli_saren.get("/api/v1/tramites/backoffice/solicitudes/").json()), 1)

        cli_saren.patch(
            f"/api/v1/tramites/backoffice/documentos/{doc_id}/revisar/",
            {"estado_codigo": "RECHAZADO", "observacion": "Sello universitario borroso."},
            format="json",
        )
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado_actual.codigo, "OBSERVADA")

        cli_ciudadano.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
            {"requisito_id": docs_pendientes[0]["requisito_id"], "archivo": self._pdf_seguro("titulo_legible.pdf")},
            format="multipart",
        )
        for doc in docs_pendientes:
            apr = cli_saren.patch(
                f"/api/v1/tramites/backoffice/documentos/{doc['id']}/revisar/",
                {"estado_codigo": "APROBADO", "observacion": "Conforme."},
                format="json",
            )
            self.assertEqual(apr.status_code, 200)

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado_actual.codigo, "PREVALIDADA_QR")

        # 8. Cita en sede SAREN + verificación pública QR + Taquilla -> Aprobada -> Finalizada
        sede_saren = Sede.objects.filter(institucion__siglas="SAREN").first()
        cita_resp = cli_ciudadano.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/cita/",
            {
                "sede_id": str(sede_saren.id),
                "fecha": (date.today() + timedelta(days=2)).isoformat(),
                "bloque_horario": "09:00 - 10:00",
            },
            format="json",
        )
        self.assertEqual(cita_resp.status_code, 201)

        qr_resp = APIClient().get(f"/api/v1/tramites/verificar/{solicitud.codigo_expediente}/")
        self.assertEqual(qr_resp.status_code, 200)
        self.assertEqual(qr_resp.json()["estado_actual"]["codigo"], "CITA_AGENDADA")

        for estado_dest in ("EN_TAQUILLA", "APROBADA", "FINALIZADA"):
            st_resp = cli_saren.post(
                f"/api/v1/tramites/backoffice/solicitudes/{solicitud_id}/estado/",
                {"estado_codigo": estado_dest, "observacion": f"Avance a {estado_dest}"},
                format="json",
            )
            self.assertEqual(st_resp.status_code, 200, st_resp.content)

        detalle_final = cli_ciudadano.get(f"/api/v1/tramites/solicitudes/{solicitud_id}/").json()
        secuencia = [h["estado_nuevo"]["codigo"] for h in detalle_final["historial_estados"]]
        self.assertEqual(
            secuencia,
            [
                "BORRADOR",
                "EN_REVISION_DOCS",
                "OBSERVADA",
                "EN_REVISION_DOCS",
                "PREVALIDADA_QR",
                "CITA_AGENDADA",
                "EN_TAQUILLA",
                "APROBADA",
                "FINALIZADA",
            ],
        )
        tipos_verif = {v["tipo_verificacion"] for v in detalle_final["verificaciones"]}
        self.assertIn("CRUCE_ENTE_EMISOR", tipos_verif)
        self.assertIn("AUDITORIA_DOCUMENTAL", tipos_verif)
        self.assertIn("INTEGRIDAD_CRIPTOGRAFICA", tipos_verif)
        self.assertIn("VERIFICACION_QR_TAQUILLA", tipos_verif)
