"""Generador estratégico de Historial Jurídico Venezolano basado en edad, perfil y registros reales.

Criterio estratégico:
- Muestra únicamente hitos esenciales universales según la edad legal en Venezuela (Partida de Nacimiento,
  Cédula >= 9 años, RIF >= 18 años, Prioridad Adulto Mayor F>=55 / M>=60).
- Los registros opcionales (INTT, Pasaporte, Títulos, Empresas, Vivienda) SOLO aparecen cuando el ciudadano
  los ha registrado, solicitado o aprobado — nunca se imponen trámites innecesarios.
"""

from apps.tramites.models import ActivoJuridicoBoveda, SolicitudTramite
from apps.tramites.services.rif_validator import calcular_rif
from apps.users.models import Perfil


def construir_historial_juridico(perfil: Perfil) -> dict:
    activos = list(
        ActivoJuridicoBoveda.objects.filter(perfil=perfil, vigente=True).select_related(
            "tipo_recaudo", "institucion_emisora"
        )
    )
    solicitudes = list(
        SolicitudTramite.objects.filter(solicitante_perfil=perfil)
        .select_related("tipo_tramite__institucion", "estado_actual")
        .order_by("-actualizado_en")
    )

    codigos_boveda = {a.tipo_recaudo.codigo for a in activos}
    slugs_solicitud = {s.tipo_tramite.slug: s for s in solicitudes}
    entes_solicitud = {s.tipo_tramite.institucion.siglas for s in solicitudes}

    edad = perfil.edad
    es_org = perfil.es_organizacion
    rif_sugerido = None
    if not perfil.rif and perfil.tipo_documento.codigo in ("V", "E", "J", "G"):
        try:
            rif_sugerido = calcular_rif(perfil.tipo_documento.codigo, perfil.numero_documento)
        except Exception:
            rif_sugerido = None

    hitos_esenciales: list[dict] = []
    registros_opcionales: list[dict] = []

    if es_org:
        hitos_esenciales.append(
            {
                "codigo": "RIF_JURIDICO",
                "titulo": "Registro Único de Información Fiscal (RIF)",
                "ente": "SENIAT",
                "etapa_edad": "Obligatorio para personas jurídicas",
                "estado": "VIGENTE" if perfil.rif else "PENDIENTE",
                "detalle": f"RIF registrado: {perfil.rif}"
                if perfil.rif
                else "Registra tu RIF jurídico o solicita inscripción ante el SENIAT.",
                "tramite_slug": None if perfil.rif else "inscripcion-rif-primera-vez",
            }
        )
        tiene_mercantil = "constitucion-empresa-mercantil" in slugs_solicitud
        hitos_esenciales.append(
            {
                "codigo": "REGISTRO_MERCANTIL",
                "titulo": "Acta Constitutiva y Registro Mercantil",
                "ente": "SAREN",
                "etapa_edad": "Constitución societaria",
                "estado": "EN_TRAMITE" if tiene_mercantil else "PENDIENTE",
                "detalle": (
                    f"Expediente {slugs_solicitud['constitucion-empresa-mercantil'].codigo_expediente} "
                    f"({slugs_solicitud['constitucion-empresa-mercantil'].estado_actual.nombre})."
                    if tiene_mercantil
                    else "Documento fundacional de tu organización ante el Registro Mercantil."
                ),
                "tramite_slug": None if tiene_mercantil else "constitucion-empresa-mercantil",
            }
        )
    else:
        # 1. Partida de Nacimiento (0+ años - universal en Venezuela)
        sol_partida = slugs_solicitud.get("partida-nacimiento-certificada-saren")
        tiene_partida_aprobada = bool(
            sol_partida
            and sol_partida.estado_actual.codigo
            in ("APROBADO", "APROBADA", "FINALIZADO", "FINALIZADA", "PREVALIDADO_QR", "PREVALIDADA_QR")
        )
        tiene_partida_boveda = "PARTIDA_NACIMIENTO" in codigos_boveda or tiene_partida_aprobada
        hitos_esenciales.append(
            {
                "codigo": "PARTIDA_NACIMIENTO",
                "titulo": "Partida de Nacimiento Certificada",
                "ente": "SAREN",
                "etapa_edad": "Desde el nacimiento (0+ años)",
                "estado": (
                    "VIGENTE"
                    if tiene_partida_boveda
                    else ("EN_TRAMITE" if sol_partida else "PENDIENTE")
                ),
                "detalle": (
                    "Resguardada y verificada en tu Bóveda Digital para reutilización Once-Only."
                    if tiene_partida_boveda
                    else (
                        f"Solicitud {sol_partida.codigo_expediente} en estado {sol_partida.estado_actual.nombre}."
                        if sol_partida
                        else "Documento base de identidad civil. Es prerrequisito obligatorio para notas certificadas y trámites educativos."
                    )
                ),
                "tramite_slug": (
                    None if (tiene_partida_boveda or sol_partida) else "partida-nacimiento-certificada-saren"
                ),
            }
        )

        # 2. Cédula de Identidad (9+ años - obligatorio en Venezuela)
        if edad is None or edad >= 9:
            tiene_cedula = perfil.tipo_documento.codigo in ("V", "E") or "CEDULA_IDENTIDAD" in codigos_boveda
            hitos_esenciales.append(
                {
                    "codigo": "CEDULA_IDENTIDAD",
                    "titulo": "Cédula de Identidad",
                    "ente": "SAIME",
                    "etapa_edad": "Obligatoria desde los 9 años",
                    "estado": "VIGENTE" if tiene_cedula else "PENDIENTE",
                    "detalle": (
                        f"Documento {perfil.documento_formateado} "
                        f"({'verificado por OCR local' if perfil.identidad_verificada_ocr else 'asociado a tu perfil'})."
                        if tiene_cedula
                        else "Solicita tu cedulación o renovación ante el SAIME."
                    ),
                    "tramite_slug": "renovacion-cedula-identidad",
                }
            )

        # 3. Capacidad legal para menores (< 18 años) o RIF para mayores (18+ años)
        if edad is not None and edad < 18:
            if edad >= 16:
                hitos_esenciales.append(
                    {
                        "codigo": "CAPACIDAD_ADOLESCENTE",
                        "titulo": "Capacidad Legal Adolescente (16–17 años)",
                        "ente": "LOPNNA / Estado",
                        "etapa_edad": f"{edad} años actuales",
                        "estado": "ACTIVO",
                        "detalle": (
                            "Habilitado para cédula y trámites educativos; si deseas licencia juvenil INTT "
                            "requieres autorización notariada. Los trámites mercantiles y RIF se habilitan a los 18 años."
                        ),
                        "tramite_slug": None,
                    }
                )
            else:
                hitos_esenciales.append(
                    {
                        "codigo": "CAPACIDAD_MENOR",
                        "titulo": "Protección y Representación Legal (< 16 años)",
                        "ente": "LOPNNA / Estado",
                        "etapa_edad": f"{edad} años actuales",
                        "estado": "ACTIVO",
                        "detalle": "Trámites de identidad y educación gestionados junto a tus padres o representantes legales.",
                        "tramite_slug": None,
                    }
                )
        else:
            # 18+ años (o fecha pendiente por completar)
            tiene_rif = bool(perfil.rif) or "RIF_ACTUALIZADO" in codigos_boveda or "COMPROBANTE_RIF" in codigos_boveda
            sol_rif = slugs_solicitud.get("inscripcion-rif-primera-vez")
            hitos_esenciales.append(
                {
                    "codigo": "RIF_PERSONAL",
                    "titulo": "Registro Único de Información Fiscal (RIF)",
                    "ente": "SENIAT",
                    "etapa_edad": "Esencial a partir de los 18 años",
                    "estado": "VIGENTE" if tiene_rif else ("EN_TRAMITE" if sol_rif else "SUGERIDO"),
                    "detalle": (
                        f"RIF registrado: {perfil.rif or 'Verificado en bóveda'}."
                        if tiene_rif
                        else (
                            f"Solicitud {sol_rif.codigo_expediente} en estado {sol_rif.estado_actual.nombre}."
                            if sol_rif
                            else "Indispensable para trámites bancarios, laborales y notariales en Venezuela. Solicítalo ante el SENIAT."
                        )
                    ),
                    "tramite_slug": None if (tiene_rif or sol_rif) else "inscripcion-rif-primera-vez",
                }
            )

        # 4. Prioridad Adulto Mayor (F >= 55, M >= 60)
        if perfil.es_adulto_mayor:
            hitos_esenciales.append(
                {
                    "codigo": "ADULTO_MAYOR",
                    "titulo": "Atención Prioritaria Adulto Mayor",
                    "ente": "Ley Orgánica",
                    "etapa_edad": f"{edad} años · Prioridad garantizada",
                    "estado": "ACTIVO",
                    "detalle": "Tus expedientes reciben prioridad automática en revisión y taquilla presencial en todos los entes.",
                    "tramite_slug": None,
                }
            )

    # Registros opcionales estratégicos: SOLO lo que el ciudadano realmente gestionó o resguardó
    opcionales_def = [
        {
            "codigo": "MOVILIDAD_INTT",
            "titulo": "Licencia de Conducir / Vehículos",
            "ente": "INTT",
            "match": "INTT" in entes_solicitud
            or any("LICENCIA" in c or "VEHIC" in c for c in codigos_boveda),
            "slugs": ["licencia-conducir-3er-grado", "traspaso-vehiculo-intt"],
        },
        {
            "codigo": "PASAPORTE_SAIME",
            "titulo": "Pasaporte Electrónico",
            "ente": "SAIME",
            "match": "emision-pasaporte-ordinario" in slugs_solicitud
            or "anulacion-pasaporte-extravio" in slugs_solicitud
            or any("PASAPORTE" in c for c in codigos_boveda),
            "slugs": ["emision-pasaporte-ordinario", "anulacion-pasaporte-extravio"],
        },
        {
            "codigo": "TITULOS_ACADEMICOS",
            "titulo": "Títulos Académicos y Notas Certificadas",
            "ente": "MPPE / SAREN",
            "match": "MPPE_CDCE" in entes_solicitud
            or "protocolizacion-titulo-universitario" in slugs_solicitud
            or any("TITULO" in c or "NOTAS" in c for c in codigos_boveda),
            "slugs": [
                "protocolizacion-titulo-universitario",
                "copia-certificada-titulo-bachiller-notas",
            ],
        },
        {
            "codigo": "EMPRESAS_PROPIEDAD",
            "titulo": "Actividad Empresarial, Marcas y Vivienda",
            "ente": "SAREN / SAPI / RNC / SUNAVI",
            "match": any(e in entes_solicitud for e in ("SAPI", "RNC_MUN", "SUNAVI_CAT"))
            or "constitucion-empresa-mercantil" in slugs_solicitud,
            "slugs": [
                "constitucion-empresa-mercantil",
                "registro-marca-comercial-sapi",
                "inscripcion-rnc-contratistas",
            ],
        },
    ]

    for item in opcionales_def:
        if not item["match"]:
            continue
        sol_rel = next((slugs_solicitud[sl] for sl in item["slugs"] if sl in slugs_solicitud), None)
        es_final = bool(sol_rel and sol_rel.estado_actual.codigo in ("APROBADO", "APROBADA", "FINALIZADA", "FINALIZADO"))
        registros_opcionales.append(
            {
                "codigo": item["codigo"],
                "titulo": item["titulo"],
                "ente": item["ente"],
                "estado": "VIGENTE" if es_final else "EN_TRAMITE",
                "detalle": (
                    f"{sol_rel.tipo_tramite.titulo} · {sol_rel.codigo_expediente} ({sol_rel.estado_actual.nombre})."
                    if sol_rel
                    else "Documento verificado presente en tu Bóveda Digital."
                ),
                "expediente_id": str(sol_rel.id) if sol_rel else None,
            }
        )

    return {
        "perfil_completo": True if es_org else bool(perfil.fecha_nacimiento and perfil.sexo_id),
        "tipo_persona": perfil.tipo_persona,
        "edad": edad,
        "fecha_nacimiento": perfil.fecha_nacimiento.isoformat() if perfil.fecha_nacimiento else None,
        "sexo": perfil.sexo_codigo or None,
        "rango_edad_legal": perfil.rango_edad_legal,
        "es_adulto_mayor": perfil.es_adulto_mayor,
        "rif": perfil.rif or None,
        "rif_sugerido": rif_sugerido,
        "hitos_esenciales": hitos_esenciales,
        "registros_opcionales": registros_opcionales,
    }
