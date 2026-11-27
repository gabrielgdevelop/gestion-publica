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
        "titulo": "Ente receptor temporalmente fuera de línea",
        "mensaje": (
            "Tu expediente fue aprobado y resguardado de forma íntegra en TrámitesVE. "
            "El servidor del ente receptor no respondió en este instante; la sincronización "
            "quedó encolada de forma segura (Outbox) con reintento automático e idempotente."
        ),
        "accion_sugerida": "esperar-sincronizacion-outbox",
    },
    "MSG_AUTOGESTION_PRESIDENTE": {
        "codigo": "MSG_AUTOGESTION_PRESIDENTE",
        "titulo": "Autogestión ejecutiva auditada registrada",
        "mensaje": (
            "La acción ejecutiva sobre el expediente propio fue ejecutada bajo protocolo "
            "de doble factor OTP y justificación escrita. Se generó registro inmutable en "
            "auditoría y notificación inmediata a la Inspectoría y al Ministro Master."
        ),
        "accion_sugerida": "ver-auditoria",
    },
    "ERR_CICLO_DAG_DETECTADO": {
        "codigo": "ERR_CICLO_DAG_DETECTADO",
        "titulo": "Dependencia circular prohibida en el grafo de trámites",
        "mensaje": (
            "No es posible registrar esta dependencia porque introduciría un ciclo cerrado "
            "en el Grafo Acíclico Dirigido (DAG) de prerrequisitos estatales."
        ),
        "accion_sugerida": "revisar-dependencias-dag",
    },
    "MSG_OCR_FALLIDO": {
        "codigo": "MSG_OCR_FALLIDO",
        "titulo": "No se pudo verificar la imagen de la cédula",
        "mensaje": (
            "La imagen cargada no permitió extraer con claridad el número de cédula o no "
            "coincide con el documento ingresado. Sube una fotografía nítida, sin reflejos "
            "y con buena iluminación."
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
        "titulo": "Acceso restringido por aislamiento multi-institucional",
        "mensaje": (
            "Tu credencial institucional no tiene jurisdicción sobre este ente ni sobre "
            "el expediente solicitado. El intento ha quedado registrado en la bitácora."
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
