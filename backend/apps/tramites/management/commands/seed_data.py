from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.instituciones.models import Institucion, Sede, TipoEntidad
from apps.tramites.models import (
    CampoRecaudo,
    CategoriaTramite,
    ConceptoPago,
    EstadoDocumento,
    EstadoSolicitud,
    OpcionRegla,
    ReglaCondicional,
    Requisito,
    TipoRecaudo,
    TipoTramite,
    TramiteRequisito,
)
from apps.users.models import (
    AsignacionFuncionario,
    Direccion,
    Estado,
    Municipio,
    Parroquia,
    Perfil,
    RolFuncionario,
    TipoDocumentoIdentidad,
)


class Command(BaseCommand):
    help = "Siembra el modelo base de TrámitesVE en 3FN (SAIME, SAREN, SENIAT y MINCYT)."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        self.stdout.write("Iniciando carga del modelo base TrámitesVE (SAIME · SAREN · SENIAT)...")

        tipos_doc = self._seed_tipos_documento()
        parroquias = self._seed_geografia()
        roles = self._seed_roles_funcionario()
        instituciones, sedes = self._seed_instituciones_y_sedes(parroquias)
        self._seed_estados()
        categorias = self._seed_categorias()
        requisitos = self._seed_recaudos_y_requisitos(instituciones)
        self._seed_tramites(instituciones, categorias, requisitos)
        self._seed_cuentas(tipos_doc, parroquias, roles, instituciones, sedes)

        self.stdout.write(self.style.SUCCESS("Modelo base TrámitesVE cargado exitosamente."))

    def _seed_tipos_documento(self) -> dict[str, TipoDocumentoIdentidad]:
        definiciones = [
            ("V", "Venezolano (Cédula / RIF)", r"^\d{6,10}$", TipoDocumentoIdentidad.AplicaA.AMBOS),
            ("E", "Extranjero (Cédula / RIF)", r"^\d{6,10}$", TipoDocumentoIdentidad.AplicaA.NATURAL),
            ("P", "Pasaporte", r"^[A-Z0-9]{6,12}$", TipoDocumentoIdentidad.AplicaA.NATURAL),
            ("J", "Jurídico (RIF Empresa)", r"^\d{8,10}$", TipoDocumentoIdentidad.AplicaA.ORGANIZACION),
            ("G", "Gubernamental (RIF Ente)", r"^\d{8,10}$", TipoDocumentoIdentidad.AplicaA.ORGANIZACION),
            ("C", "Comuna / Consejo Comunal", r"^\d{7,10}$", TipoDocumentoIdentidad.AplicaA.ORGANIZACION),
        ]
        resultado: dict[str, TipoDocumentoIdentidad] = {}
        for codigo, nombre, regex, aplica_a in definiciones:
            obj, _ = TipoDocumentoIdentidad.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "regex_validacion": regex,
                    "aplica_a": aplica_a,
                    "activo": True,
                },
            )
            resultado[codigo] = obj
        return resultado

    def _seed_geografia(self) -> dict[str, Parroquia]:
        mapa_geo = {
            "Distrito Capital": {
                "Libertador": ["Catedral", "El Recreo", "Altagracia", "San Bernardino"],
            },
            "Bolívar": {
                "Caroní": ["Cachamay", "Universidad", "Unare", "Simón Bolívar"],
                "Angostura del Orinoco": ["Catedral", "Vista Hermosa"],
            },
            "Miranda": {
                "Chacao": ["Chacao"],
                "Baruta": ["Nuestra Señora del Rosario de Baruta", "Las Minas"],
            },
            "Carabobo": {
                "Valencia": ["San José", "Catedral"],
            },
            "Zulia": {
                "Maracaibo": ["Chiquinquirá", "Olegario Villalobos"],
            },
            "Lara": {
                "Iribarren": ["Catedral", "Concepción"],
            },
        }
        parroquias: dict[str, Parroquia] = {}
        for nombre_estado, municipios in mapa_geo.items():
            estado, _ = Estado.objects.get_or_create(nombre=nombre_estado)
            for nombre_mun, lista_parroquias in municipios.items():
                municipio, _ = Municipio.objects.get_or_create(estado=estado, nombre=nombre_mun)
                for nombre_parr in lista_parroquias:
                    parr, _ = Parroquia.objects.get_or_create(municipio=municipio, nombre=nombre_parr)
                    parroquias[f"{nombre_estado}:{nombre_mun}:{nombre_parr}"] = parr
        return parroquias

    def _seed_roles_funcionario(self) -> dict[str, RolFuncionario]:
        roles_def = [
            ("TAQUILLA", "Operador de Taquilla", "Escanea QR y atiende citas presenciales en sede.", False, False, False),
            ("REVISOR_TECNICO", "Revisor Documental", "Audita recaudos digitales y observa expedientes.", True, False, False),
            ("SUPERVISOR_ENTE", "Supervisor de Ente", "Aprueba recaudos, emite resoluciones y versiona trámites.", True, True, True),
            ("ADMIN_GLOBAL", "Administrador Nacional MINCYT", "Supervisión transversal de todos los entes y catálogos.", True, True, True),
        ]
        resultado: dict[str, RolFuncionario] = {}
        for codigo, nombre, desc, aprueba, resuelve, versiona in roles_def:
            obj, _ = RolFuncionario.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "descripcion": desc,
                    "puede_aprobar_docs": aprueba,
                    "puede_emitir_resolucion": resuelve,
                    "puede_versionar_tramites": versiona,
                },
            )
            resultado[codigo] = obj
        return resultado

    def _crear_direccion(self, parroquia: Parroquia, detalle: str, ref: str = "") -> Direccion:
        direccion, _ = Direccion.objects.get_or_create(
            parroquia=parroquia,
            detalle=detalle,
            defaults={"punto_referencia": ref},
        )
        return direccion

    def _seed_instituciones_y_sedes(
        self,
        parroquias: dict[str, Parroquia],
    ) -> tuple[dict[str, Institucion], dict[str, Sede]]:
        tipos_def = [
            ("IDENTIFICACION", "Identificación y Migración", "Emisión de cédulas, pasaportes y registro biométrico."),
            ("TRIBUTARIO", "Administración Tributaria", "Registro fiscal, RIF y solvencias tributarias."),
            ("REGISTRO_NOTARIA", "Registros Públicos y Notarías", "Protocolización de títulos, actas mercantiles y poderes."),
            ("RECTORIA_TECNOLOGICA", "Rectoría Tecnológica", "Coordinación de simplificación administrativa estatal."),
        ]
        tipos_entidad: dict[str, TipoEntidad] = {}
        for codigo, nombre, desc in tipos_def:
            obj, _ = TipoEntidad.objects.update_or_create(
                codigo=codigo,
                defaults={"nombre": nombre, "descripcion": desc},
            )
            tipos_entidad[codigo] = obj

        inst_def = [
            ("SAIME", "Servicio Administrativo de Identificación, Migración y Extranjería", "IDENTIFICACION", True),
            ("SENIAT", "Servicio Nacional Integrado de Administración Aduanera y Tributaria", "TRIBUTARIO", True),
            ("SAREN", "Servicio Autónomo de Registros y Notarías", "REGISTRO_NOTARIA", True),
            ("MINCYT", "Ministerio del Poder Popular para Ciencia y Tecnología", "RECTORIA_TECNOLOGICA", False),
        ]
        instituciones: dict[str, Institucion] = {}
        for siglas, nombre, tipo_cod, interop in inst_def:
            obj, _ = Institucion.objects.update_or_create(
                siglas=siglas,
                defaults={
                    "nombre": nombre,
                    "tipo_entidad": tipos_entidad[tipo_cod],
                    "soporta_interoperabilidad": interop,
                },
            )
            instituciones[siglas] = obj

        parr_ccs = parroquias["Distrito Capital:Libertador:Catedral"]
        parr_recreo = parroquias["Distrito Capital:Libertador:El Recreo"]
        parr_univ = parroquias["Bolívar:Caroní:Universidad"]
        parr_chacao = parroquias["Miranda:Chacao:Chacao"]

        sedes_def = [
            ("SAIME_CCS", "SAIME", "Sede Central Plaza Miranda", parr_ccs, "Av. Baralt, Edif. SAIME", "Frente a Plaza Miranda", 120),
            ("SAIME_CARONI", "SAIME", "Oficina Puerto Ordaz", parr_univ, "Av. Guayana, C.C. Alta Vista", "Nivel Planta Baja", 80),
            ("SENIAT_CCS", "SENIAT", "Gerencia Regional Plaza Venezuela", parr_recreo, "Torre SENIAT, Plaza Venezuela", "Al lado de Torre La Previsora", 100),
            ("SENIAT_CHACAO", "SENIAT", "Sector de Tributos Internos Chacao", parr_chacao, "Av. Francisco de Miranda, Torre Este", "Nivel Mezzanina", 70),
            ("SAREN_CCS", "SAREN", "Registro Principal del Distrito Capital", parr_ccs, "Av. Urdaneta, Esquina Carmelitas", "Frente al BCV", 75),
            ("SAREN_CARONI", "SAREN", "Registro Mercantil Segundo de Bolívar", parr_univ, "Av. Guayana, Torre Empresarial Caroní", "Piso 3", 55),
            ("MINCYT_SEDE", "MINCYT", "Sede Central MINCYT", parr_ccs, "Av. Universidad, Esquina El Chorro", "Torre Ministerial", 30),
        ]
        sedes: dict[str, Sede] = {}
        for clave, inst_siglas, nombre, parr, det, ref, cap in sedes_def:
            direccion = self._crear_direccion(parr, det, ref)
            sede, _ = Sede.objects.update_or_create(
                institucion=instituciones[inst_siglas],
                nombre=nombre,
                defaults={
                    "direccion": direccion,
                    "capacidad_diaria_citas": cap,
                    "activa": True,
                },
            )
            sedes[clave] = sede

        return instituciones, sedes

    def _seed_estados(self) -> None:
        estados_sol = [
            (1, "BORRADOR", "Borrador", "slate", False),
            (2, "EN_REVISION_DOCS", "En revisión documental", "amber", False),
            (3, "OBSERVADA", "Observada (requiere corrección)", "rose", False),
            (4, "PREVALIDADA_QR", "Pre-validada con QR", "emerald", False),
            (5, "CITA_AGENDADA", "Cita agendada en sede", "blue", False),
            (6, "EN_TAQUILLA", "En atención de taquilla", "indigo", False),
            (7, "APROBADA", "Aprobada", "teal", False),
            (8, "RECHAZADA", "Rechazada", "red", True),
            (9, "FINALIZADA", "Finalizada / Entregada", "green", True),
        ]
        for orden, codigo, nombre, color, es_final in estados_sol:
            EstadoSolicitud.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "color_ui": color,
                    "es_estado_final": es_final,
                    "orden": orden,
                },
            )

        estados_doc = [
            ("PENDIENTE", "Pendiente por consignar"),
            ("CARGADO", "Cargado por solicitante"),
            ("EXONERADO_INTEROPERABILIDAD", "Validado automáticamente por el ente"),
            ("EN_REVISION", "En revisión técnica"),
            ("APROBADO", "Aprobado por funcionario"),
            ("RECHAZADO", "Rechazado (requiere reemplazo)"),
            ("VENCIDO", "Documento vencido"),
        ]
        for codigo, nombre in estados_doc:
            EstadoDocumento.objects.update_or_create(codigo=codigo, defaults={"nombre": nombre})

    def _seed_categorias(self) -> dict[str, CategoriaTramite]:
        cats = [
            ("Identidad", "identidad", "id-card"),
            ("Tributario", "tributario", "receipt"),
            ("Registros", "registros", "file-signature"),
        ]
        resultado: dict[str, CategoriaTramite] = {}
        for nombre, slug, icono in cats:
            obj, _ = CategoriaTramite.objects.update_or_create(
                slug=slug,
                defaults={"nombre": nombre, "icono": icono},
            )
            resultado[slug] = obj
        return resultado

    def _seed_recaudos_y_requisitos(self, instituciones: dict[str, Institucion]) -> dict[str, Requisito]:
        tipos_rec_def = [
            ("IDENTIDAD", "Documento de Identidad", 3650, False),
            ("SOLVENCIA_FISCAL", "Solvencia o Registro Fiscal", 365, True),
            ("DOCUMENTO_LEGAL", "Documento Legal / Académico", 180, False),
            ("REGISTRO_MERCANTIL", "Documento Registral / Mercantil", None, False),
            ("PAGO_ARANCEL", "Comprobante de Pago de Arancel", 60, True),
        ]
        tipos_rec: dict[str, TipoRecaudo] = {}
        for cod, nom, vig, req_v in tipos_rec_def:
            obj, _ = TipoRecaudo.objects.update_or_create(
                codigo=cod,
                defaults={"nombre": nom, "vigencia_dias": vig, "requiere_vencimiento": req_v},
            )
            tipos_rec[cod] = obj

        # Campos dinámicos normalizados por tipo de recaudo (evita crear tablas por institución)
        campos_def = [
            ("DOCUMENTO_LEGAL", "institucion_emisora_doc", "Universidad / Ente Emisor", CampoRecaudo.TipoDato.TEXTO, False, 1),
            ("DOCUMENTO_LEGAL", "tomo", "Número de Tomo", CampoRecaudo.TipoDato.CODIGO, False, 2),
            ("DOCUMENTO_LEGAL", "folio", "Número de Folio", CampoRecaudo.TipoDato.CODIGO, False, 3),
            ("REGISTRO_MERCANTIL", "registro_mercantil", "Registro Mercantil", CampoRecaudo.TipoDato.TEXTO, False, 1),
            ("REGISTRO_MERCANTIL", "numero_expediente_mercantil", "Número de Expediente Mercantil", CampoRecaudo.TipoDato.CODIGO, False, 2),
            ("SOLVENCIA_FISCAL", "ejercicio_fiscal", "Ejercicio Fiscal (Año)", CampoRecaudo.TipoDato.NUMERO, False, 1),
            ("SOLVENCIA_FISCAL", "numero_planilla", "Número de Planilla SENIAT", CampoRecaudo.TipoDato.CODIGO, False, 2),
        ]
        for tipo_cod, clave, etiq, tdato, req_campo, orden in campos_def:
            CampoRecaudo.objects.update_or_create(
                tipo_recaudo=tipos_rec[tipo_cod],
                clave=clave,
                defaults={
                    "etiqueta": etiq,
                    "tipo_dato": tdato,
                    "requerido": req_campo,
                    "orden": orden,
                },
            )

        reqs_def = [
            ("CEDULA_SAIME", "Verificación de Cédula de Identidad", "Validación directa de identidad y biometría ante SAIME.", "IDENTIDAD", "SAIME", "PDF,JPG,PNG", 5),
            ("PARTIDA_NACIMIENTO", "Partida de Nacimiento Certificada", "Requerida en casos de menor de edad o corrección de filiación.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
            ("DENUNCIA_EXTRAVIO", "Constancia de Denuncia por Extravío o Robo", "Emitida por órgano receptor de denuncias.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
            ("COMPROBANTE_ARANCEL", "Comprobante de Pago de Arancel / Tasa", "Recibo bancario o planilla electrónica cancelada.", "PAGO_ARANCEL", None, "PDF,JPG,PNG", 5),
            ("RIF_SENIAT", "Registro de Información Fiscal (RIF) y Estatus ISLR", "Validación automática de RIF activo ante SENIAT.", "SOLVENCIA_FISCAL", "SENIAT", "PDF", 5),
            ("DECLARACION_ISLR", "Última Declaración Definitiva de ISLR", "Planilla de declaración y certificado electrónico.", "SOLVENCIA_FISCAL", None, "PDF", 5),
            ("ACTA_CONSTITUTIVA", "Acta Constitutiva y Estatutos Sociales", "Documento mercantil visado por abogado o registrado.", "REGISTRO_MERCANTIL", None, "PDF", 5),
            ("RESERVA_NOMBRE", "Planilla de Reserva de Denominación Mercantil", "Aprobada previamente ante el Registro Mercantil.", "REGISTRO_MERCANTIL", None, "PDF", 5),
            ("BALANCE_APERTURA", "Balance de Apertura Visado por Contador Público", "Inventario de aportes de capital social.", "DOCUMENTO_LEGAL", None, "PDF", 5),
            ("VERIFICACION_SAREN", "Antecedente Registral SAREN", "Consulta automática de estatus registral ante SAREN.", "REGISTRO_MERCANTIL", "SAREN", "PDF", 5),
            ("TITULO_UNIVERSITARIO", "Título Universitario Original Digitalizado", "Pergamino escaneado por ambas caras en alta resolución.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
            ("NOTAS_CERTIFICADAS", "Fondo Negro y Notas Certificadas", "Avaladas por la secretaría universitaria.", "DOCUMENTO_LEGAL", None, "PDF", 5),
        ]
        requisitos: dict[str, Requisito] = {}
        for clave, nombre, desc, tipo_cod, emisora_siglas, formatos, max_mb in reqs_def:
            obj, _ = Requisito.objects.update_or_create(
                nombre=nombre,
                defaults={
                    "tipo_recaudo": tipos_rec[tipo_cod],
                    "institucion_emisora": instituciones[emisora_siglas] if emisora_siglas else None,
                    "descripcion": desc,
                    "formatos_permitidos": formatos,
                    "tamano_max_mb": max_mb,
                },
            )
            requisitos[clave] = obj
        return requisitos

    def _agregar_req(
        self,
        tramite: TipoTramite,
        requisito: Requisito,
        opcion: OpcionRegla | None = None,
        obligatorio: bool = True,
    ) -> None:
        TramiteRequisito.objects.update_or_create(
            tipo_tramite=tramite,
            requisito=requisito,
            opcion_activadora=opcion,
            defaults={"es_obligatorio": obligatorio},
        )

    def _seed_tramites(
        self,
        instituciones: dict[str, Institucion],
        categorias: dict[str, CategoriaTramite],
        req: dict[str, Requisito],
    ) -> None:
        # 1. SAIME - Renovación de Cédula
        t1, _ = TipoTramite.objects.update_or_create(
            slug="renovacion-cedula",
            defaults={
                "institucion": instituciones["SAIME"],
                "categoria": categorias["identidad"],
                "titulo": "Renovación de Cédula de Identidad",
                "descripcion_corta": "Actualiza tu documento de identidad con validación directa de identidad y cita en sede SAIME.",
                "tiempo_estimado": "1 día hábil",
                "costo_base": "Exonerado",
                "vigencia": "10 años",
                "canal": "Pre-validación Digital + Taquilla SAIME",
                "requiere_cita": True,
                "version": "v2.1",
                "activo": True,
            },
        )
        r1, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t1, clave="motivo",
            defaults={"pregunta": "¿Cuál es el motivo de la renovación?", "orden": 1},
        )
        OpcionRegla.objects.update_or_create(regla=r1, valor="vencimiento", defaults={"etiqueta": "Vencimiento o deterioro", "orden": 1})
        op_ext, _ = OpcionRegla.objects.update_or_create(regla=r1, valor="extravio", defaults={"etiqueta": "Extravío o robo", "orden": 2})
        self._agregar_req(t1, req["CEDULA_SAIME"])
        self._agregar_req(t1, req["DENUNCIA_EXTRAVIO"], op_ext)
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t1, codigo="EXONERACION_CEDULA",
            defaults={"nombre": "Trámite gratuito por Ley de Identificación", "monto": Decimal("0.00"), "moneda": "VES", "es_exoneracion": True},
        )

        # 2. SAIME - Emisión o Prórroga de Pasaporte Ordinario
        t2, _ = TipoTramite.objects.update_or_create(
            slug="pasaporte-ordinario-saime",
            defaults={
                "institucion": instituciones["SAIME"],
                "categoria": categorias["identidad"],
                "titulo": "Emisión de Pasaporte Ordinario",
                "descripcion_corta": "Solicita tu pasaporte electrónico con validación biométrica SAIME, pago de arancel y cita presencial.",
                "tiempo_estimado": "8 días hábiles",
                "costo_base": "Según modalidad (Ordinaria / Expresa)",
                "vigencia": "10 años",
                "canal": "Pre-validación Digital + Captación SAIME",
                "requiere_cita": True,
                "version": "v1.3",
                "activo": True,
            },
        )
        r2_edad, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t2, clave="titular",
            defaults={"pregunta": "¿Para quién es el pasaporte?", "orden": 1},
        )
        OpcionRegla.objects.update_or_create(regla=r2_edad, valor="adulto", defaults={"etiqueta": "Mayor de edad", "orden": 1})
        op_menor, _ = OpcionRegla.objects.update_or_create(regla=r2_edad, valor="menor", defaults={"etiqueta": "Niño, niña o adolescente", "orden": 2})

        r2_mod, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t2, clave="modalidad",
            defaults={"pregunta": "¿Qué modalidad de emisión necesitas?", "orden": 2},
        )
        OpcionRegla.objects.update_or_create(regla=r2_mod, valor="ordinaria", defaults={"etiqueta": "Ordinaria (8 días hábiles)", "orden": 1})
        op_exp, _ = OpcionRegla.objects.update_or_create(regla=r2_mod, valor="expresa", defaults={"etiqueta": "Habilitación Expresa (48h)", "orden": 2})

        self._agregar_req(t2, req["CEDULA_SAIME"])
        self._agregar_req(t2, req["COMPROBANTE_ARANCEL"])
        self._agregar_req(t2, req["PARTIDA_NACIMIENTO"], op_menor)
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t2, codigo="ARANCEL_PASAPORTE_BASE",
            defaults={"nombre": "Tasa de Emisión de Pasaporte Ordinario", "monto": Decimal("7200.00"), "moneda": "VES", "es_exoneracion": False},
        )
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t2, codigo="HABILITACION_EXPRESA",
            defaults={"opcion_activadora": op_exp, "nombre": "Recargo por Habilitación Expresa (48h)", "monto": Decimal("3500.00"), "moneda": "VES", "es_exoneracion": False},
        )

        # 3. SENIAT - Inscripción o Actualización de RIF
        t3, _ = TipoTramite.objects.update_or_create(
            slug="actualizacion-rif",
            defaults={
                "institucion": instituciones["SENIAT"],
                "categoria": categorias["tributario"],
                "titulo": "Inscripción o Actualización de RIF",
                "descripcion_corta": "Actualiza tu Registro de Información Fiscal natural o jurídico con verificación directa ante SAIME y SENIAT.",
                "tiempo_estimado": "24 horas",
                "costo_base": "Exonerado",
                "vigencia": "3 años",
                "canal": "Digital + Validación SENIAT",
                "requiere_cita": False,
                "version": "v1.4",
                "activo": True,
            },
        )
        r3, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t3, clave="tipo_contribuyente",
            defaults={"pregunta": "¿Qué tipo de contribuyente eres?", "orden": 1},
        )
        OpcionRegla.objects.update_or_create(regla=r3, valor="natural", defaults={"etiqueta": "Persona Natural", "orden": 1})
        op_jur, _ = OpcionRegla.objects.update_or_create(regla=r3, valor="juridico", defaults={"etiqueta": "Persona Jurídica / Empresa", "orden": 2})
        self._agregar_req(t3, req["RIF_SENIAT"])
        self._agregar_req(t3, req["ACTA_CONSTITUTIVA"], op_jur)

        # 4. SENIAT - Certificado de Solvencia Fiscal Electrónica
        t4, _ = TipoTramite.objects.update_or_create(
            slug="solvencia-fiscal-seniat",
            defaults={
                "institucion": instituciones["SENIAT"],
                "categoria": categorias["tributario"],
                "titulo": "Certificado de Solvencia Fiscal Electrónica",
                "descripcion_corta": "Emite tu constancia de solvencia tributaria verificando RIF y última declaración ISLR ante SENIAT.",
                "tiempo_estimado": "2 días hábiles",
                "costo_base": "Exonerado",
                "vigencia": "90 días",
                "canal": "Pre-validación Digital + Gerencia SENIAT",
                "requiere_cita": True,
                "version": "v1.0",
                "activo": True,
            },
        )
        self._agregar_req(t4, req["RIF_SENIAT"])
        self._agregar_req(t4, req["DECLARACION_ISLR"])

        # 5. SAREN - Protocolización de Título Universitario
        t5, _ = TipoTramite.objects.update_or_create(
            slug="registro-titulo-universitario",
            defaults={
                "institucion": instituciones["SAREN"],
                "categoria": categorias["registros"],
                "titulo": "Protocolización de Título Universitario",
                "descripcion_corta": "Registra tu título profesional ante el Registro Principal SAREN validando identidad y consignando recaudos en digital.",
                "tiempo_estimado": "3 días hábiles",
                "costo_base": "650 VES",
                "vigencia": "Permanente",
                "canal": "Pre-validación Digital + Registro Principal SAREN",
                "requiere_cita": True,
                "version": "v3.0",
                "activo": True,
            },
        )
        r5, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t5, clave="modalidad_saren",
            defaults={"pregunta": "¿Qué modalidad de protocolización prefieres?", "orden": 1},
        )
        OpcionRegla.objects.update_or_create(regla=r5, valor="ordinaria", defaults={"etiqueta": "Tramitación Ordinaria (3 días)", "orden": 1})
        op_saren_urg, _ = OpcionRegla.objects.update_or_create(regla=r5, valor="habilitada", defaults={"etiqueta": "Habilitación Urgente (24 horas)", "orden": 2})
        self._agregar_req(t5, req["CEDULA_SAIME"])
        self._agregar_req(t5, req["VERIFICACION_SAREN"])
        self._agregar_req(t5, req["TITULO_UNIVERSITARIO"])
        self._agregar_req(t5, req["NOTAS_CERTIFICADAS"])
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t5, codigo="TASA_REGISTRO_TITULO",
            defaults={"nombre": "Tasa Base de Protocolización de Título", "monto": Decimal("650.00"), "moneda": "VES", "es_exoneracion": False},
        )
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t5, codigo="HABILITACION_SAREN_24H",
            defaults={"opcion_activadora": op_saren_urg, "nombre": "Tasa de Habilitación Urgente SAREN", "monto": Decimal("450.00"), "moneda": "VES", "es_exoneracion": False},
        )

        # 6. SAREN - Registro de Acta Constitutiva Mercantil
        t6, _ = TipoTramite.objects.update_or_create(
            slug="registro-acta-constitutiva-saren",
            defaults={
                "institucion": instituciones["SAREN"],
                "categoria": categorias["registros"],
                "titulo": "Registro de Acta Constitutiva Mercantil",
                "descripcion_corta": "Constituye tu empresa o firma personal ante el Registro Mercantil SAREN con revisión previa documental.",
                "tiempo_estimado": "5 días hábiles",
                "costo_base": "1.800 VES",
                "vigencia": "Permanente",
                "canal": "Pre-validación Digital + Registro Mercantil SAREN",
                "requiere_cita": True,
                "version": "v1.2",
                "activo": True,
            },
        )
        self._agregar_req(t6, req["RIF_SENIAT"])
        self._agregar_req(t6, req["VERIFICACION_SAREN"])
        self._agregar_req(t6, req["RESERVA_NOMBRE"])
        self._agregar_req(t6, req["ACTA_CONSTITUTIVA"])
        self._agregar_req(t6, req["BALANCE_APERTURA"])
        self._agregar_req(t6, req["COMPROBANTE_ARANCEL"])

    def _crear_perfil_usuario(
        self,
        *,
        email: str,
        password: str,
        tipo_persona: str,
        tipo_doc: TipoDocumentoIdentidad,
        numero_doc: str,
        direccion: Direccion,
        telefono: str = "",
        nombres: str = "",
        apellidos: str = "",
        nombre_organizacion: str = "",
        firma_personal: str = "",
        is_staff: bool = False,
        is_superuser: bool = False,
    ) -> Perfil:
        username = f"{tipo_doc.codigo}-{numero_doc}"
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "first_name": nombres[:150],
                "last_name": apellidos[:150],
                "is_staff": is_staff,
                "is_superuser": is_superuser,
            },
        )
        if created:
            user.set_password(password)
            user.save()
        else:
            user.email = email
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.save(update_fields=["email", "is_staff", "is_superuser"])

        perfil, _ = Perfil.objects.update_or_create(
            user=user,
            defaults={
                "tipo_persona": tipo_persona,
                "tipo_documento": tipo_doc,
                "numero_documento": numero_doc,
                "direccion": direccion,
                "telefono": telefono,
                "nombres": nombres,
                "apellidos": apellidos,
                "nombre_organizacion": nombre_organizacion,
                "firma_personal": firma_personal,
            },
        )
        return perfil

    def _seed_cuentas(
        self,
        tipos_doc: dict[str, TipoDocumentoIdentidad],
        parroquias: dict[str, Parroquia],
        roles: dict[str, RolFuncionario],
        instituciones: dict[str, Institucion],
        sedes: dict[str, Sede],
    ) -> None:
        clave_demo = "TramitesVE2026*"
        parr_ccs = parroquias["Distrito Capital:Libertador:El Recreo"]
        parr_univ = parroquias["Bolívar:Caroní:Universidad"]

        dir_ciudadano = self._crear_direccion(parr_ccs, "Av. Solano López, Res. El Recreo, Piso 4, Apto 4B", "Cerca de Metro Sabana Grande")
        dir_org = self._crear_direccion(parr_univ, "Av. Guayana, Torre Empresarial Orinoco, Piso 6", "Alta Vista")

        # 1. Ciudadano
        self._crear_perfil_usuario(
            email="ciudadano@tramites.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="25481920",
            direccion=dir_ciudadano,
            telefono="+58 412-5550101",
            nombres="Carlos Eduardo",
            apellidos="Mendoza Rivas",
        )

        # 2. Organización / Empresa
        self._crear_perfil_usuario(
            email="empresa@organizacion.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.ORGANIZACION,
            tipo_doc=tipos_doc["J"],
            numero_doc="401234567",
            direccion=dir_org,
            telefono="+58 286-9614420",
            nombre_organizacion="Soluciones Tecnológicas Orinoco C.A.",
            firma_personal="Soluciones Orinoco",
        )

        # 3. Funcionario SAIME
        perfil_saime = self._crear_perfil_usuario(
            email="funcionario.saime@saime.gob.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="18234567",
            direccion=dir_ciudadano,
            telefono="+58 414-5550202",
            nombres="María Alejandra",
            apellidos="Pérez Delgado",
            is_staff=True,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil_saime,
            institucion=instituciones["SAIME"],
            activo=True,
            defaults={
                "sede": sedes["SAIME_CCS"],
                "rol": roles["SUPERVISOR_ENTE"],
                "codigo_empleado": "SAIME-0412",
            },
        )

        # 4. Funcionario SAREN
        perfil_saren = self._crear_perfil_usuario(
            email="funcionario.saren@saren.gob.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="16987432",
            direccion=dir_ciudadano,
            telefono="+58 424-5550303",
            nombres="José Gregorio",
            apellidos="Salazar Rojas",
            is_staff=True,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil_saren,
            institucion=instituciones["SAREN"],
            activo=True,
            defaults={
                "sede": sedes["SAREN_CCS"],
                "rol": roles["SUPERVISOR_ENTE"],
                "codigo_empleado": "SAREN-0089",
            },
        )

        # 5. Funcionario SENIAT
        perfil_seniat = self._crear_perfil_usuario(
            email="funcionario.seniat@seniat.gob.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="19543210",
            direccion=dir_ciudadano,
            telefono="+58 416-5550404",
            nombres="Luisa Fernanda",
            apellidos="Gómez Briceño",
            is_staff=True,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil_seniat,
            institucion=instituciones["SENIAT"],
            activo=True,
            defaults={
                "sede": sedes["SENIAT_CCS"],
                "rol": roles["REVISOR_TECNICO"],
                "codigo_empleado": "SENIAT-0118",
            },
        )

        # 6. Admin Global MINCYT
        perfil_admin = self._crear_perfil_usuario(
            email="admin@mincyt.gob.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="14111222",
            direccion=dir_ciudadano,
            telefono="+58 212-5550001",
            nombres="Andrés Felipe",
            apellidos="Vásquez Torres",
            is_staff=True,
            is_superuser=True,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil_admin,
            institucion=instituciones["MINCYT"],
            activo=True,
            defaults={
                "sede": sedes["MINCYT_SEDE"],
                "rol": roles["ADMIN_GLOBAL"],
                "codigo_empleado": "MINCYT-0001",
            },
        )
