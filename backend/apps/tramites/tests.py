from datetime import date, timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.instituciones.models import Sede
from apps.tramites.models import Inmueble, SolicitudTramite


class EcosistemaTramitesVETest(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        # Verificar que seed_data es 100% idempotente
        call_command("seed_data")
        call_command("seed_data")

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

    def _pdf_falso(self, nombre: str = "documento.pdf") -> SimpleUploadedFile:
        contenido = b"%PDF-1.4\n%TramitesVE documento de prueba\n%%EOF"
        return SimpleUploadedFile(nombre, contenido, content_type="application/pdf")

    def test_identidad_unificada_y_contexto_institucional(self) -> None:
        _, ciudadano = self._login("ciudadano@tramites.ve")
        self.assertEqual(ciudadano["usuario"]["rol_contexto"], "CIUDADANO")
        self.assertFalse(ciudadano["usuario"]["es_funcionario"])
        self.assertEqual(ciudadano["usuario"]["asignaciones"], [])

        _, empresa = self._login("empresa@inmobiliaria.ve")
        self.assertEqual(empresa["usuario"]["rol_contexto"], "ORGANIZACION")
        self.assertFalse(empresa["usuario"]["es_funcionario"])

        _, func_inmob = self._login("funcionario.inmob@saren.gob.ve")
        self.assertEqual(func_inmob["usuario"]["rol_contexto"], "FUNCIONARIO")
        self.assertTrue(func_inmob["usuario"]["es_funcionario"])
        self.assertEqual(func_inmob["usuario"]["asignaciones"][0]["institucion"]["siglas"], "REG_INMOB")
        self.assertEqual(
            func_inmob["usuario"]["asignaciones"][0]["institucion"]["tipo_entidad"]["codigo"],
            "INMOBILIARIO",
        )

    def test_flujo_completo_inmobiliario_once_only_y_tracking(self) -> None:
        cli_empresa, _ = self._login("empresa@inmobiliaria.ve")
        cli_saime, _ = self._login("funcionario.saime@saime.gob.ve")
        cli_inmob, _ = self._login("funcionario.inmob@saren.gob.ve")

        # 1. Evaluar reglas y aranceles condicionales
        eval_resp = cli_empresa.post(
            "/api/v1/tramites/protocolizacion-compra-venta-inmueble/evaluar/",
            {"respuestas": {"destino_inmueble": "local_comercial", "modalidad": "urgente"}},
            format="json",
        )
        self.assertEqual(eval_resp.status_code, 200)
        eval_data = eval_resp.json()
        self.assertTrue(eval_data["requiere_inmueble"])
        self.assertEqual(len(eval_data["requisitos"]), 7)
        codigos_arancel = {c["codigo"] for c in eval_data["conceptos_pago"]}
        self.assertIn("ARANCEL_BASE_REGISTRO", codigos_arancel)
        self.assertIn("RECARGO_LOCAL_COMERCIAL", codigos_arancel)
        self.assertIn("HABILITACION_URGENTE", codigos_arancel)

        # 2. Crear expediente inmobiliario con el inmueble sembrado en Cachamay
        inmueble = Inmueble.objects.get(ficha_catastral="CAT-BOL-CAR-2026-0041")
        crear_resp = cli_empresa.post(
            "/api/v1/tramites/protocolizacion-compra-venta-inmueble/solicitudes/",
            {
                "respuestas_reglas": {"destino_inmueble": "local_comercial", "modalidad": "urgente"},
                "inmueble_id": str(inmueble.id),
            },
            format="json",
        )
        self.assertEqual(crear_resp.status_code, 201, crear_resp.content)
        solicitud_data = crear_resp.json()
        solicitud_id = solicitud_data["id"]
        self.assertEqual(solicitud_data["estado_actual"]["codigo"], "BORRADOR")
        self.assertEqual(len(solicitud_data["documentos"]), 7)

        # 3. Interoperabilidad Multi-Ente Once-Only (4 exonerados, 3 por adjuntar)
        cruce_resp = cli_empresa.post(
            f"/api/v1/interoperabilidad/solicitudes/{solicitud_id}/cruzar/",
            format="json",
        )
        self.assertEqual(cruce_resp.status_code, 200, cruce_resp.content)
        cruce_data = cruce_resp.json()
        self.assertEqual(cruce_data["exonerados_interoperabilidad"], 4)
        self.assertEqual(cruce_data["pendientes_por_adjuntar"], 3)

        # 4. Intentar subir archivo con magic bytes falsos debe fallar (400)
        detalle = cli_empresa.get(f"/api/v1/tramites/solicitudes/{solicitud_id}/").json()
        docs_pendientes = [d for d in detalle["documentos"] if d["estado"]["codigo"] == "PENDIENTE"]
        self.assertEqual(len(docs_pendientes), 3)

        archivo_malo = SimpleUploadedFile("fake.pdf", b"NOT_A_REAL_PDF", content_type="application/pdf")
        bad_resp = cli_empresa.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
            {"requisito_id": docs_pendientes[0]["requisito_id"], "archivo": archivo_malo},
            format="multipart",
        )
        self.assertEqual(bad_resp.status_code, 400)

        # Subir los 3 PDFs reales -> expediente pasa automáticamente a EN_REVISION_DOCS
        for idx, doc in enumerate(docs_pendientes):
            up_resp = cli_empresa.post(
                f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
                {"requisito_id": doc["requisito_id"], "archivo": self._pdf_falso(f"recaudo_{idx}.pdf")},
                format="multipart",
            )
            self.assertEqual(up_resp.status_code, 200, up_resp.content)
            self.assertEqual(up_resp.json()["estado"]["codigo"], "CARGADO")

        solicitud = SolicitudTramite.objects.get(id=solicitud_id)
        self.assertEqual(solicitud.estado_actual.codigo, "EN_REVISION_DOCS")

        # 5. Aislamiento por entidad: Funcionario SAIME NO ve expedientes de REG_INMOB
        saime_list = cli_saime.get("/api/v1/tramites/backoffice/solicitudes/").json()
        self.assertEqual(len(saime_list), 0)

        # 6. Funcionario REG_INMOB sí ve el expediente, rechaza 1 doc -> OBSERVADA
        inmob_list = cli_inmob.get("/api/v1/tramites/backoffice/solicitudes/").json()
        self.assertEqual(len(inmob_list), 1)

        doc_observado_id = docs_pendientes[0]["id"]
        rej_resp = cli_inmob.patch(
            f"/api/v1/tramites/backoffice/documentos/{doc_observado_id}/revisar/",
            {"estado_codigo": "RECHAZADO", "observacion": "Sello de abogado ilegible en página 2."},
            format="json",
        )
        self.assertEqual(rej_resp.status_code, 200, rej_resp.content)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado_actual.codigo, "OBSERVADA")

        # Empresa reemplaza el documento -> vuelve a EN_REVISION_DOCS
        reup_resp = cli_empresa.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/documentos/",
            {"requisito_id": docs_pendientes[0]["requisito_id"], "archivo": self._pdf_falso("recaudo_0_v2.pdf")},
            format="multipart",
        )
        self.assertEqual(reup_resp.status_code, 200)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado_actual.codigo, "EN_REVISION_DOCS")

        # Funcionario aprueba los 3 documentos cargados -> promueve automáticamente a PREVALIDADA_QR
        for doc in docs_pendientes:
            apr_resp = cli_inmob.patch(
                f"/api/v1/tramites/backoffice/documentos/{doc['id']}/revisar/",
                {"estado_codigo": "APROBADO", "observacion": "Documento íntegro y conforme."},
                format="json",
            )
            self.assertEqual(apr_resp.status_code, 200, apr_resp.content)

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado_actual.codigo, "PREVALIDADA_QR")

        # 7. Agendar cita en sede del Registro Inmobiliario
        sede = Sede.objects.filter(institucion__siglas="REG_INMOB").first()
        cita_resp = cli_empresa.post(
            f"/api/v1/tramites/solicitudes/{solicitud_id}/cita/",
            {
                "sede_id": str(sede.id),
                "fecha": (date.today() + timedelta(days=3)).isoformat(),
                "bloque_horario": "09:00 - 10:00",
            },
            format="json",
        )
        self.assertEqual(cita_resp.status_code, 201, cita_resp.content)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado_actual.codigo, "CITA_AGENDADA")

        # 8. Verificación pública QR por código de expediente
        pub_client = APIClient()
        qr_resp = pub_client.get(f"/api/v1/tramites/verificar/{solicitud.codigo_expediente}/")
        self.assertEqual(qr_resp.status_code, 200)
        self.assertTrue(qr_resp.json()["valido"])
        self.assertEqual(qr_resp.json()["estado_actual"]["codigo"], "CITA_AGENDADA")

        # 9. Taquilla -> Aprobada -> Finalizada y verificar línea de tiempo inmutable
        for estado_dest in ("EN_TAQUILLA", "APROBADA", "FINALIZADA"):
            st_resp = cli_inmob.post(
                f"/api/v1/tramites/backoffice/solicitudes/{solicitud_id}/estado/",
                {"estado_codigo": estado_dest, "observacion": f"Avance a {estado_dest}"},
                format="json",
            )
            self.assertEqual(st_resp.status_code, 200, st_resp.content)

        detalle_final = cli_empresa.get(f"/api/v1/tramites/solicitudes/{solicitud_id}/").json()
        self.assertEqual(detalle_final["estado_actual"]["codigo"], "FINALIZADA")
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
