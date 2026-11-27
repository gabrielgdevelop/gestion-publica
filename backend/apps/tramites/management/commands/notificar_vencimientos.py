from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.core.services.notification_dispatcher import enviar_notificacion
from apps.tramites.models import ActivoJuridicoBoveda


class Command(BaseCommand):
    help = "Notifica a ciudadanos cuyos documentos en Bóveda vencen en los próximos 30 días."

    def handle(self, *args, **options):
        hoy = timezone.now().date()
        limite = hoy + timedelta(days=30)
        activos = ActivoJuridicoBoveda.objects.select_related(
            "perfil__user", "tipo_recaudo", "institucion_emisora"
        ).filter(
            vigente=True,
            notificado_por_vencer=False,
            fecha_vencimiento__isnull=False,
            fecha_vencimiento__lte=limite,
        )
        enviados = 0
        for act in activos:
            email = act.perfil.user.email
            if not email:
                continue
            enviar_notificacion(
                plantilla="vencimiento_documento_boveda",
                destinatario=email,
                titulo=f"Tu documento {act.tipo_recaudo.nombre} está próximo a vencer",
                cuerpo=(
                    f"El documento '{act.tipo_recaudo.nombre}' resguardado en tu Bóveda Ciudadana "
                    f"vence el {act.fecha_vencimiento.isoformat()}. Inicia su renovación a tiempo."
                ),
                institucion_origen_id=act.institucion_emisora_id,
            )
            act.notificado_por_vencer = True
            act.save(update_fields=["notificado_por_vencer", "actualizado_en"])
            enviados += 1

        self.stdout.write(self.style.SUCCESS(f"[notificar_vencimientos] {enviados} alertas enviadas."))
