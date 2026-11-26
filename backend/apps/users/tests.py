from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.users.models import Parroquia, TipoDocumentoIdentidad


class RegistroYPerfilUsersTest(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        call_command("seed_data")

    def setUp(self) -> None:
        cache.clear()

    def test_registro_sin_ubicacion_no_expone_otp_y_actualiza_direccion_despues(self) -> None:
        client = APIClient()
        tipo_v = TipoDocumentoIdentidad.objects.get(codigo="V")
        correo = "nuevo.ciudadano@tramites.ve"

        # 1. Iniciar registro sin enviar dirección
        init_resp = client.post(
            "/api/v1/auth/registro/iniciar/",
            {
                "email": correo,
                "password": "ClaveSegura2026*",
                "tipo_persona": "NATURAL",
                "tipo_documento_id": str(tipo_v.id),
                "numero_documento": "29876543",
                "nombres": "Gabriel",
                "apellidos": "González",
            },
            format="json",
        )
        self.assertEqual(init_resp.status_code, 200, init_resp.content)
        body = init_resp.json()
        # Seguridad: el código OTP jamás debe viajar en la respuesta HTTP
        self.assertNotIn("codigo", body)
        self.assertNotIn("codigo_verificacion_local", body)

        # 2. Confirmar con el código almacenado en caché del servidor
        pendiente = cache.get(f"reg_otp:{correo}")
        self.assertIsNotNone(pendiente)
        conf_resp = client.post(
            "/api/v1/auth/registro/confirmar/",
            {"email": correo, "codigo": pendiente["codigo"]},
            format="json",
        )
        self.assertEqual(conf_resp.status_code, 201, conf_resp.content)
        data = conf_resp.json()
        # Seguridad: JWT viaja solo en cookie HttpOnly, jamás en JSON
        self.assertNotIn("access", data)
        self.assertNotIn("refresh", data)
        self.assertIn("tramitesve_access", conf_resp.cookies)
        self.assertTrue(conf_resp.cookies["tramitesve_access"]["httponly"])
        self.assertIsNone(data["usuario"]["direccion"])
        self.assertEqual(data["usuario"]["rol_contexto"], "CIUDADANO")

        # 3. Registrar ubicación posteriormente usando la cookie HttpOnly emitida por Django
        parroquia = Parroquia.objects.first()
        dir_resp = client.patch(
            "/api/v1/auth/mi-direccion/",
            {
                "parroquia_id": str(parroquia.id),
                "detalle": "Calle Colegio Americano, Edif. Central",
                "punto_referencia": "Frente a la plaza",
            },
            format="json",
        )
        self.assertEqual(dir_resp.status_code, 200, dir_resp.content)
        self.assertIsNotNone(dir_resp.json()["usuario"]["direccion"])
        self.assertEqual(
            dir_resp.json()["usuario"]["direccion"]["parroquia"],
            parroquia.nombre,
        )

        # 4. Actualizar perfil, cambiar correo y cambiar contraseña
        perfil_resp = client.patch(
            "/api/v1/auth/mi-perfil/",
            {"nombres": "Gabriel Enrique", "apellidos": "González", "telefono": "04141234567"},
            format="json",
        )
        self.assertEqual(perfil_resp.status_code, 200, perfil_resp.content)
        self.assertEqual(perfil_resp.json()["usuario"]["telefono"], "04141234567")

        correo_resp = client.patch(
            "/api/v1/auth/seguridad/correo/",
            {"password_actual": "ClaveSegura2026*", "nuevo_email": "gabriel.actualizado@tramites.ve"},
            format="json",
        )
        self.assertEqual(correo_resp.status_code, 200, correo_resp.content)
        self.assertEqual(correo_resp.json()["usuario"]["email"], "gabriel.actualizado@tramites.ve")

        pass_resp = client.patch(
            "/api/v1/auth/seguridad/password/",
            {"password_actual": "ClaveSegura2026*", "nueva_password": "NuevaClave2026*"},
            format="json",
        )
        self.assertEqual(pass_resp.status_code, 200, pass_resp.content)

        # 5. Logout revoca el token en caché/Redis e invalida llamadas posteriores
        token_previo = conf_resp.cookies["tramitesve_access"].value
        logout_resp = client.post("/api/v1/auth/logout/")
        self.assertEqual(logout_resp.status_code, 200)
        client.cookies["tramitesve_access"] = token_previo
        me_revocado = client.get("/api/v1/auth/me/")
        self.assertEqual(me_revocado.status_code, 401)

    def test_validacion_tipo_documento_por_tipo_persona(self) -> None:
        client = APIClient()
        tipo_j = TipoDocumentoIdentidad.objects.get(codigo="J")
        resp = client.post(
            "/api/v1/auth/registro/iniciar/",
            {
                "email": "invalido@tramites.ve",
                "password": "ClaveSegura2026*",
                "tipo_persona": "NATURAL",
                "tipo_documento_id": str(tipo_j.id),
                "numero_documento": "401112223",
                "nombres": "Test",
                "apellidos": "Natural",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
