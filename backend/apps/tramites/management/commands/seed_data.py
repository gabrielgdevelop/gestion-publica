from django.core.management.base import BaseCommand
from django.db import transaction
from apps.tramites.management.seeders.cuentas_seeder import seed_cuentas_oficiales
from apps.tramites.management.seeders.identidad_seeder import seed_identidad_y_finanzas
from apps.tramites.management.seeders.instituciones_seeder import seed_instituciones
from apps.tramites.management.seeders.recaudos_seeder import seed_recaudos_y_estados
from apps.tramites.management.seeders.tramites_seeder import seed_tramites_y_dag


class Command(BaseCommand):
    help = "Siembra idempotente de TrámitesVE (catálogos fijos 3FN, 27 bancos SUDEBAN, roles/permisos N:M, 8 entes, 12 trámites, DAG y perfiles)."

    @transaction.atomic
    def handle(self, *args, **options):
        id_ctx = seed_identidad_y_finanzas()
        inst_ctx = seed_instituciones(id_ctx["parroquias"])
        rec_ctx = seed_recaudos_y_estados(inst_ctx["instituciones"])
        tramites = seed_tramites_y_dag(
            inst_ctx["instituciones"],
            rec_ctx["categorias"],
            rec_ctx["requisitos"],
            tipos_cobro=rec_ctx["tipos_cobro"],
            canales=rec_ctx["canales"],
            vigencias=rec_ctx["vigencias"],
            tiempos=rec_ctx["tiempos"],
            politicas_edad=rec_ctx["politicas_edad"],
            clasificaciones=rec_ctx["clasificaciones"],
            tipos_dependencia=rec_ctx["tipos_dependencia"],
            monedas=id_ctx["monedas"],
        )
        perfiles = seed_cuentas_oficiales(
            id_ctx["tipos_doc"],
            id_ctx["sexos"],
            id_ctx["roles"],
            inst_ctx["instituciones"],
            inst_ctx["sedes"],
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"[seed_data] OK · {len(inst_ctx['instituciones'])} instituciones, "
                f"{len(tramites)} trámites, {len(perfiles)} perfiles, 27 bancos SUDEBAN y DAG inicial."
            )
        )
