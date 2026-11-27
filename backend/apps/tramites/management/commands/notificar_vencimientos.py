from django.core.management.base import BaseCommand

from apps.tramites.services.vencimientos_service import (
    DIAS_ANTICIPACION_VENCIMIENTO,
    despachar_alertas_vencimiento,
)


class Command(BaseCommand):
    help = "Notifica a ciudadanos cuyos documentos en Bóveda vencen en los próximos 30 días (o ya vencieron)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dias",
            type=int,
            default=DIAS_ANTICIPACION_VENCIMIENTO,
            help="Días de anticipación para el aviso de vencimiento (por defecto: 30).",
        )

    def handle(self, *args, **options):
        dias = max(1, int(options.get("dias") or DIAS_ANTICIPACION_VENCIMIENTO))
        res = despachar_alertas_vencimiento(dias_anticipacion=dias)
        self.stdout.write(
            self.style.SUCCESS(
                f"[notificar_vencimientos] Ventana={res['dias_anticipacion']}d · "
                f"{res['enviados']} alertas enviadas ({res['evaluados']} evaluadas)."
            )
        )
