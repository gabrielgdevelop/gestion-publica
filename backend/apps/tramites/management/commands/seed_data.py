from django.core.management.base import BaseCommand
from django.db import transaction

from apps.tramites.management.seeders.cuentas_seeder import seed_cuentas_prueba
from apps.tramites.management.seeders.identidad_seeder import (
    seed_geografia,
    seed_roles_funcionario,
    seed_tipos_documento,
)
from apps.tramites.management.seeders.instituciones_seeder import seed_instituciones_y_sedes
from apps.tramites.management.seeders.recaudos_seeder import (
    seed_categorias,
    seed_estados,
    seed_recaudos_y_requisitos,
)
from apps.tramites.management.seeders.tramites_seeder import seed_tramites_base


class Command(BaseCommand):
    help = "Siembra el modelo base de TrámitesVE en 3FN (SAIME, SAREN, SENIAT y MINCYT)."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        self.stdout.write("Iniciando carga del modelo base TrámitesVE (SAIME · SAREN · SENIAT)...")

        tipos_doc = seed_tipos_documento()
        parroquias = seed_geografia()
        roles = seed_roles_funcionario()
        instituciones, sedes = seed_instituciones_y_sedes(parroquias)
        seed_estados()
        categorias = seed_categorias()
        requisitos = seed_recaudos_y_requisitos(instituciones)
        seed_tramites_base(instituciones, categorias, requisitos)
        seed_cuentas_prueba(tipos_doc, parroquias, roles, instituciones, sedes)

        self.stdout.write(self.style.SUCCESS("Modelo base TrámitesVE cargado exitosamente."))
