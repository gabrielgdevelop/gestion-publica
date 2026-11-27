"""Señales automáticas para poblar las tablas históricas append-only en cada cambio de estado/datos."""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.pagos.models import HistorialEstadosOrdenPago, OrdenPago
from apps.tramites.models import (
    CitaTaquilla,
    DocumentoSolicitud,
    HistorialAsignacionesFuncionario,
    HistorialEstadosCita,
    HistorialEstadosDocumento,
    HistorialPerfiles,
    HistorialTipoTramites,
    TipoTramite,
)
from apps.users.models import (
    AsignacionFuncionario,
    Perfil,
    PerfilDireccion,
    PerfilRegistroFiscal,
)


@receiver(pre_save, sender=DocumentoSolicitud)
def _capturar_previo_documento(sender, instance: DocumentoSolicitud, **kwargs):
    if instance.pk:
        prev = sender.all_objects.filter(pk=instance.pk).values("estado_id").first()
        instance._prev_estado_id = prev["estado_id"] if prev else None
    else:
        instance._prev_estado_id = None


@receiver(post_save, sender=DocumentoSolicitud)
def _registrar_historial_documento(sender, instance: DocumentoSolicitud, created: bool, **kwargs):
    prev_id = getattr(instance, "_prev_estado_id", None)
    if created or prev_id != instance.estado_id:
        HistorialEstadosDocumento.objects.create(
            documento=instance,
            estado_anterior_id=None if created else prev_id,
            estado_nuevo_id=instance.estado_id,
            actor_perfil_id=instance.revisado_por_perfil_id,
            observacion=instance.observacion_revision or ("Creación de recaudo" if created else "Cambio de estado"),
        )


@receiver(pre_save, sender=CitaTaquilla)
def _capturar_previo_cita(sender, instance: CitaTaquilla, **kwargs):
    if instance.pk:
        prev = sender.all_objects.filter(pk=instance.pk).values(
            "estado_cita_id", "sede_id", "fecha", "bloque_horario_id"
        ).first()
        instance._prev_cita = prev
    else:
        instance._prev_cita = None


@receiver(post_save, sender=CitaTaquilla)
def _registrar_historial_cita(sender, instance: CitaTaquilla, created: bool, **kwargs):
    prev = getattr(instance, "_prev_cita", None)
    cambio = (
        created
        or not prev
        or prev["estado_cita_id"] != instance.estado_cita_id
        or prev["sede_id"] != instance.sede_id
        or prev["fecha"] != instance.fecha
        or prev["bloque_horario_id"] != instance.bloque_horario_id
    )
    if cambio:
        HistorialEstadosCita.objects.create(
            cita=instance,
            estado_anterior_id=None if (created or not prev) else prev["estado_cita_id"],
            estado_nuevo_id=instance.estado_cita_id,
            sede_id=instance.sede_id,
            fecha=instance.fecha,
            bloque_horario_id=instance.bloque_horario_id,
            actor_perfil_id=instance.atendido_por_perfil_id,
            observacion="Cita programada" if created else "Actualización/transición de cita",
        )


@receiver(pre_save, sender=OrdenPago)
def _capturar_previo_orden_pago(sender, instance: OrdenPago, **kwargs):
    if instance.pk:
        prev = sender.all_objects.filter(pk=instance.pk).values("estado_id", "intentos_fallidos").first()
        instance._prev_orden = prev
    else:
        instance._prev_orden = None


@receiver(post_save, sender=OrdenPago)
def _registrar_historial_orden_pago(sender, instance: OrdenPago, created: bool, **kwargs):
    prev = getattr(instance, "_prev_orden", None)
    cambio = (
        created
        or not prev
        or prev["estado_id"] != instance.estado_id
        or prev["intentos_fallidos"] != instance.intentos_fallidos
    )
    if cambio:
        HistorialEstadosOrdenPago.objects.create(
            orden_pago=instance,
            estado_anterior_id=None if (created or not prev) else prev["estado_id"],
            estado_nuevo_id=instance.estado_id,
            intentos_fallidos=instance.intentos_fallidos,
            observacion="Orden creada" if created else "Actualización de orden de pago",
        )


@receiver(pre_save, sender=Perfil)
def _capturar_previo_perfil(sender, instance: Perfil, **kwargs):
    if instance.pk:
        prev = sender.all_objects.filter(pk=instance.pk).values(
            "tipo_documento_id",
            "numero_documento",
            "denominacion_principal",
            "denominacion_secundaria",
            "telefono",
            "identidad_verificada_ocr",
        ).first()
        instance._prev_perfil = prev
    else:
        instance._prev_perfil = None


@receiver(post_save, sender=Perfil)
def _registrar_historial_perfil(sender, instance: Perfil, created: bool, **kwargs):
    prev = getattr(instance, "_prev_perfil", None)
    actual = {
        "tipo_documento_id": instance.tipo_documento_id,
        "numero_documento": instance.numero_documento,
        "denominacion_principal": instance.denominacion_principal,
        "denominacion_secundaria": instance.denominacion_secundaria,
        "telefono": instance.telefono,
        "identidad_verificada_ocr": instance.identidad_verificada_ocr,
    }
    if created or prev != actual:
        HistorialPerfiles.objects.create(
            perfil=instance,
            tipo_documento_id=instance.tipo_documento_id,
            numero_documento=instance.numero_documento,
            denominacion_principal=instance.denominacion_principal,
            denominacion_secundaria=instance.denominacion_secundaria,
            rif=instance.rif,
            telefono=instance.telefono,
            direccion_id=instance.direccion_id,
            identidad_verificada_ocr=instance.identidad_verificada_ocr,
            motivo_cambio="CREACION" if created else "ACTUALIZACION",
        )


@receiver(post_save, sender=PerfilRegistroFiscal)
def _registrar_historial_perfil_rif(sender, instance: PerfilRegistroFiscal, created: bool, **kwargs):
    perfil = instance.perfil
    HistorialPerfiles.objects.create(
        perfil=perfil,
        tipo_documento_id=perfil.tipo_documento_id,
        numero_documento=perfil.numero_documento,
        denominacion_principal=perfil.denominacion_principal,
        denominacion_secundaria=perfil.denominacion_secundaria,
        rif=perfil.rif,
        telefono=perfil.telefono,
        direccion_id=perfil.direccion_id,
        identidad_verificada_ocr=perfil.identidad_verificada_ocr,
        motivo_cambio="ASIGNACION_RIF" if created else "ACTUALIZACION_RIF",
    )


@receiver(post_save, sender=PerfilDireccion)
def _registrar_historial_perfil_direccion(sender, instance: PerfilDireccion, created: bool, **kwargs):
    perfil = instance.perfil
    HistorialPerfiles.objects.create(
        perfil=perfil,
        tipo_documento_id=perfil.tipo_documento_id,
        numero_documento=perfil.numero_documento,
        denominacion_principal=perfil.denominacion_principal,
        denominacion_secundaria=perfil.denominacion_secundaria,
        rif=perfil.rif,
        telefono=perfil.telefono,
        direccion_id=perfil.direccion_id,
        identidad_verificada_ocr=perfil.identidad_verificada_ocr,
        motivo_cambio="ASIGNACION_DIRECCION" if created else "ACTUALIZACION_DIRECCION",
    )


@receiver(pre_save, sender=AsignacionFuncionario)
def _capturar_previo_asignacion(sender, instance: AsignacionFuncionario, **kwargs):
    if instance.pk:
        prev = sender.all_objects.filter(pk=instance.pk).values(
            "institucion_id", "sede_id", "rol_id", "codigo_empleado", "activo"
        ).first()
        instance._prev_asig = prev
    else:
        instance._prev_asig = None


@receiver(post_save, sender=AsignacionFuncionario)
def _registrar_historial_asignacion(sender, instance: AsignacionFuncionario, created: bool, **kwargs):
    prev = getattr(instance, "_prev_asig", None)
    actual = {
        "institucion_id": instance.institucion_id,
        "sede_id": instance.sede_id,
        "rol_id": instance.rol_id,
        "codigo_empleado": instance.codigo_empleado,
        "activo": instance.activo,
    }
    if created or prev != actual:
        HistorialAsignacionesFuncionario.objects.create(
            asignacion=instance,
            perfil_id=instance.perfil_id,
            institucion_id=instance.institucion_id,
            sede_id=instance.sede_id,
            rol_id=instance.rol_id,
            codigo_empleado=instance.codigo_empleado,
            activo=instance.activo,
            motivo_cambio="CREACION" if created else "ACTUALIZACION",
        )


@receiver(pre_save, sender=TipoTramite)
def _capturar_previo_tramite(sender, instance: TipoTramite, **kwargs):
    if instance.pk:
        prev = sender.all_objects.filter(pk=instance.pk).values(
            "version", "titulo", "tipo_cobro_id", "monto_base_usd", "canal_id", "vigencia_id", "requiere_cita", "activo"
        ).first()
        instance._prev_tramite = prev
    else:
        instance._prev_tramite = None


@receiver(post_save, sender=TipoTramite)
def _registrar_historial_tramite(sender, instance: TipoTramite, created: bool, **kwargs):
    prev = getattr(instance, "_prev_tramite", None)
    actual = {
        "version": instance.version,
        "titulo": instance.titulo,
        "tipo_cobro_id": instance.tipo_cobro_id,
        "monto_base_usd": instance.monto_base_usd,
        "canal_id": instance.canal_id,
        "vigencia_id": instance.vigencia_id,
        "requiere_cita": instance.requiere_cita,
        "activo": instance.activo,
    }
    if created or prev != actual:
        HistorialTipoTramites.objects.create(
            tipo_tramite=instance,
            version=instance.version,
            titulo=instance.titulo,
            tipo_cobro_id=instance.tipo_cobro_id,
            monto_base_usd=instance.monto_base_usd,
            canal_id=instance.canal_id,
            vigencia_id=instance.vigencia_id,
            requiere_cita=instance.requiere_cita,
            activo=instance.activo,
            motivo_cambio="CREACION" if created else "VERSIONADO",
        )
