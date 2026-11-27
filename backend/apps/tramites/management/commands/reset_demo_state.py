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
        ReportePagoMovil.objects.all().delete()
        OrdenPago.objects.all().delete()
        MensajeExpediente.objects.all().delete()
        CitaTaquilla.objects.all().delete()
        CertificadoEmitido.objects.all().delete()
        VerificacionRegistro.objects.all().delete()
        VersionDocumento.objects.all().delete()
        DocumentoSolicitud.objects.all().delete()
        SolicitudTramite.objects.all().delete()
        ActivoJuridicoBoveda.objects.all().delete()
        EventoOutbox.objects.all().delete()
        LogCorreo.objects.all().delete()

        # Remueve entes dinámicos creados en demos anteriores (ej. MINIA) para volver a demostrarlos en vivo
        TipoTramite.objects.filter(institucion__creado_por_master=True).delete()
        Institucion.objects.filter(creado_por_master=True).delete()

        cache.clear()
        call_command("seed_data")
        self.stdout.write(self.style.SUCCESS("[reset_demo_state] Plataforma lista para el Pitch en Vivo (6 Actos)."))
