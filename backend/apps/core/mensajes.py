"""Diccionario centralizado de mensajes institucionales (Sección 9.3 Especificación Maestra).

Todo error funcional, bloqueo legal o notificación ciudadana debe referenciar estas claves
para garantizar lenguaje soberano, claro, sin jerga técnica ni códigos crudos expuestos.
"""

MENSAJES_INSTITUCIONALES: dict[str, dict[str, str]] = {
    "MSG_SENIAT_RIF_EXISTE": {
        "codigo": "MSG_SENIAT_RIF_EXISTE",
        "titulo": "Ya posees un RIF registrado ante el SENIAT",
        "mensaje": (
            "Tu número de cédula ya posee un Registro Único de Información Fiscal (RIF) "
            "asociado en la base de datos del SENIAT. En Venezuela el RIF es único e vitalicio "
            "para cada ciudadano. Hemos redirigido tu solicitud a Recuperación o Actualización de RIF."
        ),
        "accion_sugerida": "recuperacion-actualizacion-rif",
    },
    "MSG_MPPE_PLANTEL_CERRADO": {
        "codigo": "MSG_MPPE_PLANTEL_CERRADO",
        "titulo": "Plantel educativo con cierre histórico registrado",
        "mensaje": (
            "El plantel educativo consultado por Código DEA figura como CERRADO o inactivo "
            "en el registro del MPPE. El archivo académico histórico es custodiado por la "
            "Zona Educativa (CDCE) correspondiente. Tu solicitud de copia certificada es "
            "gratuita y se enrutará automáticamente a la Zona Educativa."
        ),
        "accion_sugerida": "copia-certificada-titulo-cdce",
    },
    "MSG_PAGO_TASA_EXPIRADA": {
        "codigo": "MSG_PAGO_TASA_EXPIRADA",
        "titulo": "Orden de pago expirada (vigencia de 24 horas)",
        "mensaje": (
            "Esta orden de pago superó las 24 horas de vigencia con la tasa BCV congelada. "
            "Para proteger la exactitud del arancel en bolívares, genera una nueva orden de "
            "pago actualizada con la tasa oficial vigente del día."
        ),
        "accion_sugerida": "regenerar-orden-pago",
    },
    "MSG_PAGO_BLOQUEADO": {
        "codigo": "MSG_PAGO_BLOQUEADO",
        "titulo": "Orden bloqueada por límite de intentos de verificación",
        "mensaje": (
            "Se alcanzó el máximo de 3 intentos fallidos de conciliación bancaria para esta "
            "orden de pago. Por seguridad financiera la orden fue bloqueada y se notificó "
            "automáticamente a la Dirección de Investigaciones y Auditoría."
        ),
        "accion_sugerida": "contactar-soporte-institucional",
    },
    "MSG_PAGO_REFERENCIA_DUPLICADA": {
        "codigo": "MSG_PAGO_REFERENCIA_DUPLICADA",
        "titulo": "Referencia bancaria ya utilizada",
        "mensaje": (
            "La combinación de banco emisor, número de referencia y fecha de pago ya fue "
            "registrada en otro expediente. Verifica el comprobante de tu Pago Móvil."
        ),
        "accion_sugerida": "verificar-comprobante",
    },
    "MSG_MENOR_BLOQUEO": {
        "codigo": "MSG_MENOR_BLOQUEO",
        "titulo": "Trámite restringido por capacidad legal de edad",
        "mensaje": (
            "De acuerdo con el ordenamiento jurídico venezolano, este trámite requiere mayoría "
            "de edad (18 años cumplidos) o autorización notariada de representante legal."
        ),
        "accion_sugerida": "consultar-tramites-habilitados",
    },
    "MSG_INTEROP_TIMEOUT": {
        "codigo": "MSG_INTEROP_TIMEOUT",
        "titulo": "Institución receptora temporalmente no disponible",
        "mensaje": (
            "Tu expediente fue aprobado y resguardado de forma segura en TrámitesVE. "
            "La institución receptora presentó un inconveniente temporal de comunicación; "
            "el envío quedó programado y se completará automáticamente sin que debas hacer nada."
        ),
        "accion_sugerida": "esperar-sincronizacion-outbox",
    },
    "MSG_AUTOGESTION_PRESIDENTE": {
        "codigo": "MSG_AUTOGESTION_PRESIDENTE",
        "titulo": "Autogestión ejecutiva auditada registrada",
        "mensaje": (
            "La acción ejecutiva sobre el expediente propio fue completada con código de "
            "verificación y justificación escrita. Quedó registrada en auditoría y se notificó "
            "de inmediato a la Inspectoría y al Ministro Master."
        ),
        "accion_sugerida": "ver-auditoria",
    },
    "ERR_CICLO_DAG_DETECTADO": {
        "codigo": "ERR_CICLO_DAG_DETECTADO",
        "titulo": "Dependencia circular no permitida entre trámites",
        "mensaje": (
            "No es posible guardar este requisito porque crea una dependencia circular "
            "(un trámite terminaría exigiéndose a sí mismo). Revisa el orden de requisitos previos."
        ),
        "accion_sugerida": "revisar-dependencias-dag",
    },
    "MSG_OCR_FALLIDO": {
        "codigo": "MSG_OCR_FALLIDO",
        "titulo": "No pudimos confirmar tu cédula en la foto",
        "mensaje": (
            "No pudimos leer con claridad el número de cédula en la imagen o no coincide con el "
            "número que escribiste. Verifica que tu cédula esté bien escrita y sube una foto "
            "enfocada, con buena luz y sin reflejos."
        ),
        "accion_sugerida": "reintentar-captura-cedula",
    },
    "MSG_PASAPORTE_ANULACION_PREVIA": {
        "codigo": "MSG_PASAPORTE_ANULACION_PREVIA",
        "titulo": "Requiere anulación previa de pasaporte extraviado",
        "mensaje": (
            "El registro del SAIME indica que posees un pasaporte activo o reportado como "
            "extraviado sin anulación de serial. Debes completar primero la Anulación de "
            "Pasaporte antes de emitir uno nuevo."
        ),
        "accion_sugerida": "anulacion-pasaporte-saime",
    },
    "MSG_SIN_PERMISO_ENTE": {
        "codigo": "MSG_SIN_PERMISO_ENTE",
        "titulo": "Acceso no permitido para esta institución",
        "mensaje": (
            "Tu perfil institucional no tiene permisos para gestionar trámites de este organismo. "
            "Verifica la institución activa en tu cuenta."
        ),
        "accion_sugerida": "verificar-contexto-activo",
    },
    "MSG_ADULTO_MAYOR_PRIORIDAD": {
        "codigo": "MSG_ADULTO_MAYOR_PRIORIDAD",
        "titulo": "Atención Prioritaria de Adulto Mayor activada",
        "mensaje": (
            "Por cumplir con el criterio legal de Adulto Mayor en Venezuela (mujeres desde "
            "55 años, hombres desde 60 años), tu expediente cuenta automáticamente con "
            "prioridad de atención en cola y taquilla."
        ),
        "accion_sugerida": "continuar-tramite",
    },
}


def obtener_mensaje(clave: str, **extra) -> dict:
    base = dict(
        MENSAJES_INSTITUCIONALES.get(
            clave,
            {
                "codigo": clave,
                "titulo": "Aviso del sistema",
                "mensaje": "Operación procesada por la plataforma TrámitesVE.",
                "accion_sugerida": "",
            },
        )
    )
    if extra:
        base.update(extra)
    return base
