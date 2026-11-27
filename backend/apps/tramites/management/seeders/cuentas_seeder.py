from datetime import date
from django.contrib.auth.models import User
from apps.users.models import AsignacionFuncionario, Perfil


def seed_cuentas_oficiales(
    tipos_doc: dict,
    sexos: dict,
    roles: dict,
    instituciones: dict,
    sedes: dict,
) -> dict:
    """Siembra perfiles de prueba determinísticos + funcionarios para las 8 instituciones."""
    usuarios_cfg = [
        # Ciudadanos de prueba (reglas 2026)
        ("ciudadano.con.rif@tramites.gob.ve", "Demo2026!", "V", "20111222", "Carlos Eduardo", "Mendoza Rivas", date(1994, 5, 14), "M", "V-20111222-7", None),
        ("ciudadano.sin.rif@tramites.gob.ve", "Demo2026!", "V", "28333444", "María Fernanda", "Castillo Peña", date(2002, 8, 22), "F", "", None),
        ("pasaporte.extraviado@tramites.gob.ve", "Demo2026!", "V", "19444555", "Luis Alberto", "Salazar Gómez", date(1991, 2, 10), "M", "V-19444555-3", None),
        ("menor15@tramites.gob.ve", "Demo2026!", "V", "34555666", "Sofía Valentina", "Pérez Morales", date(2011, 4, 12), "F", "", None),
        ("menor17@tramites.gob.ve", "Demo2026!", "V", "32666777", "Diego Alejandro", "Rojas Herrera", date(2009, 3, 18), "M", "", None),
        ("mayor65@tramites.gob.ve", "Demo2026!", "V", "6777888", "José Gregorio", "Hernández Díaz", date(1961, 1, 20), "M", "V-06777888-2", None),
        ("mayor57@tramites.gob.ve", "Demo2026!", "V", "10888999", "Carmen Elena", "Vargas Blanco", date(1969, 7, 5), "F", "V-10888999-5", None),
        # Funcionarios de los 8 entes
        ("func.saime@tramites.gob.ve", "Demo2026!", "V", "17111222", "Laura Cristina", "Paredes Gómez", date(1986, 4, 11), "F", "", ("SAIME", "FUNCIONARIO_N2", "EMP-SAIME-01")),
        ("func.seniat@tramites.gob.ve", "Demo2026!", "V", "17222333", "Miguel Ángel", "Romero Díaz", date(1985, 8, 19), "M", "", ("SENIAT", "FUNCIONARIO_N2", "EMP-SENIAT-01")),
        ("func.saren@tramites.gob.ve", "Demo2026!", "V", "17333444", "Valeria Sofía", "Medina Ruiz", date(1989, 2, 14), "F", "", ("SAREN", "FUNCIONARIO_N2", "EMP-SAREN-02")),
        ("func.intt@tramites.gob.ve", "Demo2026!", "V", "18222333", "Andrés Felipe", "Suárez León", date(1988, 11, 9), "M", "V-18222333-1", ("INTT", "FUNCIONARIO_N1", "EMP-INTT-01")),
        ("func.sunavi@tramites.gob.ve", "Demo2026!", "V", "17444555", "Daniela Beatriz", "Cordero Paz", date(1987, 6, 23), "F", "", ("SUNAVI_CAT", "FUNCIONARIO_N2", "EMP-SUNAVI-01")),
        ("func.sapi@tramites.gob.ve", "Demo2026!", "V", "17555666", "Rafael Ignacio", "Montoya Gil", date(1984, 10, 2), "M", "", ("SAPI", "FUNCIONARIO_N2", "EMP-SAPI-01")),
        ("func.rnc@tramites.gob.ve", "Demo2026!", "V", "17666777", "Mariana Isabel", "Figueroa Vera", date(1990, 1, 28), "F", "", ("RNC_MUN", "FUNCIONARIO_N2", "EMP-RNC-01")),
        ("func.mppe@tramites.gob.ve", "Demo2026!", "V", "17777888", "Pedro José", "Alvarado Cruz", date(1983, 9, 17), "M", "", ("MPPE_CDCE", "FUNCIONARIO_N2", "EMP-MPPE-01")),
        # Roles de alta gobernanza y auditoría
        ("jefe.saren@tramites.gob.ve", "Demo2026!", "V", "15111000", "Patricia Isabel", "Delgado Torres", date(1982, 6, 30), "F", "", ("SAREN", "JEFE_SEDE_DIRECTOR", "EMP-SAREN-01")),
        ("presidente.saren@tramites.gob.ve", "Demo2026!", "V", "12000111", "Ricardo Antonio", "Brito Navarro", date(1975, 9, 15), "M", "V-12000111-9", ("SAREN", "PRESIDENTE_INSTITUCION", "PRES-SAREN-01")),
        ("inspector.saren@tramites.gob.ve", "Demo2026!", "V", "14999888", "Elena Beatriz", "Quintero Silva", date(1980, 12, 3), "F", "", ("SAREN", "INSPECTOR_INVESTIGACIONES", "INSP-SAREN-01")),
        ("ministro.master@tramites.gob.ve", "Demo2026!", "V", "11000001", "Héctor Manuel", "Zambrano Acosta", date(1972, 3, 25), "M", "", ("SAIME", "MINISTRO_MASTER", "MASTER-001")),
    ]

    perfiles = {}
    for email, pwd, td_cod, num_doc, nom, ape, fnac, sexo_cod, rif, asig in usuarios_cfg:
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
                "tipo_documento": tipos_doc[td_cod],
                "numero_documento": num_doc,
                "denominacion_principal": nom,
                "denominacion_secundaria": ape,
                "fecha_nacimiento": fnac,
                "sexo": sexos.get(sexo_cod),
                "identidad_verificada_ocr": True,
                "telefono": "04141234567",
            },
        )
        if rif:
            perfil.asignar_rif(rif, es_principal=True, verificado_seniat=True)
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
