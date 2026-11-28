import re
from django.db import migrations, models
import django.db.models.deletion
import django.db.models.manager


def _parsear_rif_migracion(valor: str, codigo_default: str) -> tuple[str, str] | None:
    raw = (valor or "").strip().upper()
    if not raw:
        return None
    m = re.fullmatch(r"([VEJGP])?[\s\-]*([0-9.\s\-]+)", raw)
    if not m:
        return None
    letra = m.group(1) or codigo_default
    if letra not in ("V", "E", "J", "G", "P"):
        return None
    digitos = re.sub(r"\D", "", m.group(2))
    if len(digitos) < 7 or len(digitos) > 9:
        return None
    return letra, digitos.zfill(9)


def migrar_rifs_y_direcciones_a_pivotes(apps, schema_editor):
    Perfil = apps.get_model("users", "Perfil")
    TipoDocumentoIdentidad = apps.get_model("users", "TipoDocumentoIdentidad")
    RegistroFiscal = apps.get_model("users", "RegistroFiscal")
    PerfilRegistroFiscal = apps.get_model("users", "PerfilRegistroFiscal")
    PerfilDireccion = apps.get_model("users", "PerfilDireccion")

    tipos_por_codigo = {td.codigo.upper(): td for td in TipoDocumentoIdentidad.objects.all()}

    for perfil in Perfil.objects.select_related("tipo_documento").all():
        cod_tipo = (perfil.tipo_documento.codigo or "").upper()
        # 1. Normalizar numero_documento si traía prefijo o guiones
        num_raw = (perfil.numero_documento or "").strip().upper()
        if cod_tipo in ("V", "E", "J", "G") and num_raw.startswith(cod_tipo):
            num_raw = num_raw[len(cod_tipo) :]
        num_limpio = re.sub(r"[^A-Z0-9]", "", num_raw) if cod_tipo == "P" else re.sub(r"\D", "", num_raw)
        if num_limpio and num_limpio != perfil.numero_documento:
            Perfil.objects.filter(pk=perfil.pk).update(numero_documento=num_limpio)

        # 2. Migrar RIF existente -> identidad.registros_fiscales + pivote N:M
        rif_raw = getattr(perfil, "rif", "") or ""
        parsed = _parsear_rif_migracion(rif_raw, cod_tipo)
        if parsed:
            letra_rif, num9 = parsed
            td_rif = tipos_por_codigo.get(letra_rif)
            if td_rif:
                reg, _ = RegistroFiscal.objects.get_or_create(
                    tipo_documento=td_rif,
                    numero_rif=num9,
                    defaults={"verificado_seniat": False},
                )
                PerfilRegistroFiscal.objects.get_or_create(
                    perfil=perfil,
                    registro_fiscal=reg,
                    defaults={"es_principal": True, "activo": True},
                )

        # 3. Migrar direccion_id existente -> pivote N:M identidad.perfil_direcciones
        dir_id = getattr(perfil, "direccion_id", None)
        if dir_id:
            PerfilDireccion.objects.get_or_create(
                perfil=perfil,
                direccion_id=dir_id,
                defaults={"es_principal": True, "activo": True},
            )


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="RegistroFiscal",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("eliminado_en", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("numero_rif", models.CharField(max_length=9)),
                ("verificado_seniat", models.BooleanField(default=False)),
                (
                    "tipo_documento",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="registros_fiscales",
                        to="users.tipodocumentoidentidad",
                    ),
                ),
            ],
            options={
                "db_table": '"identidad"."registros_fiscales"',
            },
            managers=[
                ("objects", django.db.models.manager.Manager()),
                ("all_objects", django.db.models.manager.Manager()),
            ],
        ),
        migrations.CreateModel(
            name="PerfilRegistroFiscal",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("eliminado_en", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("es_principal", models.BooleanField(default=True)),
                ("activo", models.BooleanField(default=True)),
                (
                    "perfil",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="perfiles_registros_fiscales",
                        to="users.perfil",
                    ),
                ),
                (
                    "registro_fiscal",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="perfiles_asociados",
                        to="users.registrofiscal",
                    ),
                ),
            ],
            options={
                "db_table": '"identidad"."perfil_registros_fiscales"',
            },
            managers=[
                ("objects", django.db.models.manager.Manager()),
                ("all_objects", django.db.models.manager.Manager()),
            ],
        ),
        migrations.CreateModel(
            name="PerfilDireccion",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("eliminado_en", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("es_principal", models.BooleanField(default=True)),
                ("activo", models.BooleanField(default=True)),
                (
                    "direccion",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="perfiles_asociados",
                        to="users.direccion",
                    ),
                ),
                (
                    "perfil",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="perfiles_direcciones",
                        to="users.perfil",
                    ),
                ),
            ],
            options={
                "db_table": '"identidad"."perfil_direcciones"',
            },
            managers=[
                ("objects", django.db.models.manager.Manager()),
                ("all_objects", django.db.models.manager.Manager()),
            ],
        ),
        migrations.AddConstraint(
            model_name="registrofiscal",
            constraint=models.UniqueConstraint(
                fields=("tipo_documento", "numero_rif"),
                name="unique_registro_fiscal_doc_num",
            ),
        ),
        migrations.AddConstraint(
            model_name="registrofiscal",
            constraint=models.CheckConstraint(
                condition=models.Q(("numero_rif__regex", "^[0-9]{9}$")),
                name="chk_registro_fiscal_9_digitos",
            ),
        ),
        migrations.AddConstraint(
            model_name="perfilregistrofiscal",
            constraint=models.UniqueConstraint(
                fields=("perfil", "registro_fiscal"),
                name="unique_perfil_registro_fiscal",
            ),
        ),
        migrations.AddIndex(
            model_name="perfilregistrofiscal",
            index=models.Index(
                fields=["perfil", "activo", "es_principal"],
                name="idx_perfil_rif_activo",
            ),
        ),
        migrations.AddConstraint(
            model_name="perfildireccion",
            constraint=models.UniqueConstraint(
                fields=("perfil", "direccion"),
                name="unique_perfil_direccion",
            ),
        ),
        migrations.AddIndex(
            model_name="perfildireccion",
            index=models.Index(
                fields=["perfil", "activo", "es_principal"],
                name="idx_perfil_dir_activo",
            ),
        ),
        migrations.RunPython(migrar_rifs_y_direcciones_a_pivotes, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="perfil",
            name="rif",
        ),
        migrations.RemoveField(
            model_name="perfil",
            name="direccion",
        ),
        migrations.AddField(
            model_name="perfil",
            name="registros_fiscales",
            field=models.ManyToManyField(
                blank=True,
                related_name="perfiles",
                through="users.PerfilRegistroFiscal",
                to="users.registrofiscal",
            ),
        ),
        migrations.AddField(
            model_name="perfil",
            name="direcciones",
            field=models.ManyToManyField(
                blank=True,
                related_name="perfiles",
                through="users.PerfilDireccion",
                to="users.direccion",
            ),
        ),
        migrations.AddConstraint(
            model_name="perfil",
            constraint=models.CheckConstraint(
                condition=models.Q(("numero_documento__regex", "^[A-Z0-9]{5,20}$")),
                name="chk_perfil_numero_doc_canonico",
            ),
        ),
    ]
