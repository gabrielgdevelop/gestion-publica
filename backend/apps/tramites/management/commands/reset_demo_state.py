from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import EventoOutbox, LogCorreo
from apps.instituciones.models import Institucion
from apps.pagos.models import OrdenPago, ReportePagoMovil
from apps.tramites.models import (
    ActivoJuridicoBoveda,
    CertificadoEmitido,
    CitaTaquilla,
    DocumentoSolicitud,
    MensajeExpediente,
    SolicitudTramite,
    TipoTramite,
    VerificacionRegistro,
    VersionDocumento,
)


class Command(BaseCommand):
    help = "Restaura la base de datos y caché a un estado limpio e idempotente antes del pitch en vivo."

    @transaction.atomic
    def handle(self, *args, **options):
        # Limpia transacciones efímeras de demos previas (mantiene bitácoras append-only intactas)
        ReportePagoMovil.all_objects.all().hard_delete()
        OrdenPago.all_objects.all().hard_delete()
        MensajeExpediente.all_objects.all().hard_delete()
        CitaTaquilla.all_objects.all().hard_delete()
        CertificadoEmitido.all_objects.all().hard_delete()
        VerificacionRegistro.all_objects.all().hard_delete()
        VersionDocumento.all_objects.all().hard_delete()
        DocumentoSolicitud.all_objects.all().hard_delete()
        SolicitudTramite.all_objects.all().hard_delete()
        ActivoJuridicoBoveda.all_objects.all().hard_delete()
        EventoOutbox.objects.all().delete()
        LogCorreo.objects.all().delete()

        # Remueve entes dinámicos creados en demos anteriores (ej. MINIA) para volver a demostrarlos en vivo
        TipoTramite.all_objects.filter(institucion__creado_por_master=True).hard_delete()
        Institucion.all_objects.filter(creado_por_master=True).hard_delete()

        cache.clear()
        call_command("seed_data")
        self.stdout.write(self.style.SUCCESS("[reset_demo_state] Plataforma lista para el Pitch en Vivo (6 Actos)."))
