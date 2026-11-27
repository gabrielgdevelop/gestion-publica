from datetime import date
from django.contrib.auth.models import User
from apps.users.models import AsignacionFuncionario, Perfil


def seed_cuentas_oficiales(tipos_doc: dict, roles: dict, instituciones: dict, sedes: dict) -> dict:
    """Siembra los perfiles de prueba determinísticos (ciudadanos, menores, adultos mayores, funcionarios y RBAC)."""
    usuarios_cfg = [
        # (email, password, doc_tipo, num_doc, nombres, apellidos, fecha_nac, sexo, rif, rol_inst_tuple_or_None)
        ("ciudadano.con.rif@tramites.gob.ve", "Demo2026!", "V", "20111222", "Carlos Eduardo", "Mendoza Rivas", date(1994, 5, 14), "M", "V-20111222-7", None),
        ("ciudadano.sin.rif@tramites.gob.ve", "Demo2026!", "V", "28333444", "María Fernanda", "Castillo Peña", date(2002, 8, 22), "F", "", None),
        ("pasaporte.extraviado@tramites.gob.ve", "Demo2026!", "V", "19444555", "Luis Alberto", "Salazar Gómez", date(1991, 2, 10), "M", "V-19444555-3", None),
        ("menor15@tramites.gob.ve", "Demo2026!", "V", "34555666", "Sofía Valentina", "Pérez Morales", date(2011, 4, 12), "F", "", None),
        ("menor17@tramites.gob.ve", "Demo2026!", "V", "32666777", "Diego Alejandro", "Rojas Herrera", date(2009, 3, 18), "M", "", None),
        ("mayor65@tramites.gob.ve", "Demo2026!", "V", "6777888", "José Gregorio", "Hernández Díaz", date(1961, 1, 20), "M", "V-06777888-2", None),
        ("mayor57@tramites.gob.ve", "Demo2026!", "V", "10888999", "Carmen Elena", "Vargas Blanco", date(1969, 7, 5), "F", "V-10888999-5", None),
        ("func.intt@tramites.gob.ve", "Demo2026!", "V", "18222333", "Andrés Felipe", "Suárez León", date(1988, 11, 9), "M", "V-18222333-1", ("INTT", "FUNCIONARIO_N1", "EMP-INTT-01")),
        ("jefe.saren@tramites.gob.ve", "Demo2026!", "V", "15111000", "Patricia Isabel", "Delgado Torres", date(1982, 6, 30), "F", "", ("SAREN", "JEFE_SEDE_DIRECTOR", "EMP-SAREN-01")),
        ("presidente.saren@tramites.gob.ve", "Demo2026!", "V", "12000111", "Ricardo Antonio", "Brito Navarro", date(1975, 9, 15), "M", "V-12000111-9", ("SAREN", "PRESIDENTE_INSTITUCION", "PRES-SAREN-01")),
        ("inspector.saren@tramites.gob.ve", "Demo2026!", "V", "14999888", "Elena Beatriz", "Quintero Silva", date(1980, 12, 3), "F", "", ("SAREN", "INSPECTOR_INVESTIGACIONES", "INSP-SAREN-01")),
        ("ministro.master@tramites.gob.ve", "Demo2026!", "V", "11000001", "Héctor Manuel", "Zambrano Acosta", date(1972, 3, 25), "M", "", ("SAIME", "MINISTRO_MASTER", "MASTER-001")),
    ]

    perfiles = {}
    for email, pwd, td_cod, num_doc, nom, ape, fnac, sexo, rif, asig in usuarios_cfg:
        user, created = User.objects.get_or_create(
            username=email,
            defaults={
                "email": email,
                "first_name": nom,
                "last_name": ape,
                "is_staff": asig is not None and asig[1] in ("MINISTRO_MASTER", "PRESIDENTE_INSTITUCION", "JEFE_SEDE_DIRECTOR"),
            },
        )
        if created:
            user.set_password(pwd)
            user.save()

        perfil, _ = Perfil.objects.update_or_create(
            user=user,
            defaults={
                "tipo_persona": Perfil.TipoPersona.NATURAL,
                "tipo_documento": tipos_doc[td_cod],
                "numero_documento": num_doc,
                "nombres": nom,
                "apellidos": ape,
                "fecha_nacimiento": fnac,
                "sexo": sexo,
                "rif": rif,
                "identidad_verificada_ocr": True,
                "ocr_confianza": 0.98,
                "telefono": "04141234567",
            },
        )
        perfiles[email] = perfil

        if asig:
            inst_siglas, rol_cod, cod_emp = asig
            AsignacionFuncionario.objects.update_or_create(
                perfil=perfil,
                institucion=instituciones[inst_siglas],
                activo=True,
                defaults={
                    "sede": sedes.get(inst_siglas),
                    "rol": roles[rol_cod],
                    "codigo_empleado": cod_emp,
                },
            )

    return perfiles
