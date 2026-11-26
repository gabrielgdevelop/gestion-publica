from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.instituciones.models import Institucion, Sede, TipoEntidad
from apps.tramites.models import (
    CategoriaTramite,
    ConceptoPago,
    EstadoDocumento,
    EstadoSolicitud,
    Inmueble,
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
    help = "Siembra el ecosistema completo de TrámitesVE (3FN: geografía, entes, trámites nacionales e inmobiliarios y cuentas de prueba)."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        self.stdout.write("Iniciando carga del ecosistema TrámitesVE...")

        tipos_doc = self._seed_tipos_documento()
        parroquias = self._seed_geografia()
        roles = self._seed_roles_funcionario()
        instituciones, sedes = self._seed_instituciones_y_sedes(parroquias)
        self._seed_estados()
        categorias = self._seed_categorias()
        requisitos = self._seed_recaudos_y_requisitos(instituciones)
        self._seed_tramites(instituciones, categorias, requisitos)
        self._seed_cuentas_y_inmuebles(tipos_doc, parroquias, roles, instituciones, sedes)

        self.stdout.write(self.style.SUCCESS("Ecosistema TrámitesVE cargado exitosamente."))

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
                    clave = f"{nombre_estado}:{nombre_mun}:{nombre_parr}"
                    parroquias[clave] = parr
        return parroquias

    def _seed_roles_funcionario(self) -> dict[str, RolFuncionario]:
        roles_def = [
            ("TAQUILLA", "Operador de Taquilla", "Escanea QR y atiende citas presenciales.", False, False, False),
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
            ("REGISTRO_NOTARIA", "Registros Públicos y Notarías", "Protocolización de títulos, actas y poderes."),
            ("INMOBILIARIO", "Registro Inmobiliario", "Compra-venta, hipotecas y gravámenes sobre inmuebles."),
            ("CATASTRO_MUNICIPAL", "Catastro Municipal", "Cédulas catastrales y solvencias municipales."),
            ("VIVIENDA_TIERRAS", "Vivienda y Tierras Urbanas", "Solvencia FAOV y regularización de tierras."),
            ("SALUD", "Salud Pública", "Certificados sanitarios y permisos de salud."),
            ("SERVICIOS_PUBLICOS", "Servicios Públicos", "Solvencias de agua, electricidad y aseo urbano."),
            ("RECTORIA_TECNOLOGICA", "Rectoría Tecnológica", "Coordinación de interoperabilidad estatal."),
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
            ("REG_INMOB", "Registro Público Inmobiliario (SAREN)", "INMOBILIARIO", True),
            ("CATASTRO_CARONI", "Dirección de Catastro Municipal — Alcaldía de Caroní", "CATASTRO_MUNICIPAL", True),
            ("BANAVIH", "Banco Nacional de Vivienda y Hábitat (FAOV)", "VIVIENDA_TIERRAS", True),
            ("INTU", "Instituto Nacional de Tierras Urbanas", "VIVIENDA_TIERRAS", True),
            ("MPPS", "Ministerio del Poder Popular para la Salud", "SALUD", True),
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
        parr_cachamay = parroquias["Bolívar:Caroní:Cachamay"]
        parr_univ = parroquias["Bolívar:Caroní:Universidad"]
        parr_chacao = parroquias["Miranda:Chacao:Chacao"]

        sedes_def = [
            ("SAIME_CCS", "SAIME", "Sede Central Plaza Miranda", parr_ccs, "Av. Baralt, Edif. SAIME", "Frente a Plaza Miranda", 120),
            ("SAIME_CARONI", "SAIME", "Oficina Puerto Ordaz", parr_univ, "Av. Guayana, C.C. Alta Vista", "Nivel Planta Baja", 80),
            ("SENIAT_CCS", "SENIAT", "Gerencia Regional Plaza Venezuela", parr_recreo, "Torre SENIAT, Plaza Venezuela", "Al lado de Torre La Previsora", 100),
            ("SAREN_CCS", "SAREN", "Registro Principal del Distrito Capital", parr_ccs, "Av. Urdaneta, Esquina Carmelitas", "Frente al BCV", 70),
            ("REG_INMOB_CARONI", "REG_INMOB", "Registro Inmobiliario del Municipio Caroní", parr_cachamay, "Av. Atlántico, Centro Empresarial Cachamay", "Piso 2, Oficina 204", 50),
            ("REG_INMOB_CHACAO", "REG_INMOB", "Registro Inmobiliario del Municipio Chacao", parr_chacao, "Av. Francisco de Miranda, Torre Multicentro", "Nivel Mezzanina", 60),
            ("CATASTRO_CARONI_SEDE", "CATASTRO_CARONI", "Taquilla Única de Catastro Caroní", parr_cachamay, "Palacio Municipal de Caroní, San Félix / Alta Vista", "Ala Este", 65),
            ("BANAVIH_CCS", "BANAVIH", "Sede Principal BANAVIH", parr_chacao, "Av. Venezuela, El Rosal", "Torre BANAVIH", 50),
            ("INTU_CARONI", "INTU", "Gerencia Estadal Bolívar", parr_univ, "Carrera Guri, Edif. Institucional Bolívar", "Piso 1", 40),
            ("MPPS_CCS", "MPPS", "Distrito Sanitario N° 1", parr_ccs, "Centro Simón Bolívar, Torre Sur", "Piso 3", 90),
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
            ("EXONERADO_INTEROPERABILIDAD", "Exonerado por interoperabilidad estatal"),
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
            ("Inmobiliario", "inmobiliario", "building-2"),
            ("Vivienda", "vivienda", "home"),
            ("Salud", "salud", "heart-pulse"),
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
            ("SOLVENCIA_MUNICIPAL", "Ficha / Solvencia Catastral Municipal", 180, True),
            ("SOLVENCIA_FAOV", "Solvencia Habitacional FAOV", 90, True),
            ("TITULO_PROPIEDAD", "Título de Propiedad / Registral", None, False),
            ("DOCUMENTO_LEGAL", "Documento Redactado / Legal", 90, False),
            ("PLANO_TECNICO", "Plano o Levantamiento Técnico", 365, False),
            ("PAGO_ARANCEL", "Comprobante de Pago de Arancel", 60, True),
            ("CERTIFICADO_SALUD", "Constancia Médica o Sanitaria", 365, True),
        ]
        tipos_rec: dict[str, TipoRecaudo] = {}
        for cod, nom, vig, req_v in tipos_rec_def:
            obj, _ = TipoRecaudo.objects.update_or_create(
                codigo=cod,
                defaults={"nombre": nom, "vigencia_dias": vig, "requiere_vencimiento": req_v},
            )
            tipos_rec[cod] = obj

        reqs_def = [
            ("CEDULA_SAIME", "Verificación de Cédula de Identidad", "Validación directa de identidad ante SAIME.", "IDENTIDAD", "SAIME", "PDF,JPG,PNG", 5),
            ("PARTIDA_NACIMIENTO", "Partida de Nacimiento Certificada", "Requerida en casos de primera vez, menor de edad o corrección.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
            ("DENUNCIA_EXTRAVIO", "Constancia de Denuncia por Extravío o Robo", "Emitida por órgano receptor de denuncias.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
            ("RIF_SENIAT", "Registro de Información Fiscal (RIF) y Solvencia", "Validación automática de RIF activo y solvencia ISLR en SENIAT.", "SOLVENCIA_FISCAL", "SENIAT", "PDF", 5),
            ("ACTA_CONSTITUTIVA", "Acta Constitutiva y Estatutos Sociales", "Documento mercantil registrado de la empresa o firma personal.", "DOCUMENTO_LEGAL", None, "PDF", 5),
            ("TITULO_UNIVERSITARIO", "Título Universitario Original Digitalizado", "Pergamino escaneado por ambas caras en alta resolución.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
            ("NOTAS_CERTIFICADAS", "Fondo Negro y Notas Certificadas", "Avaladas por la secretaría universitaria.", "DOCUMENTO_LEGAL", None, "PDF", 5),
            ("VERIFICACION_SAREN", "Antecedente Registral SAREN", "Consulta automática de estatus registral ante SAREN.", "TITULO_PROPIEDAD", "SAREN", "PDF", 5),
            ("EXAMENES_MEDICOS", "Resultados de Exámenes de Laboratorio (VDRL / Hematología)", "Emitidos por laboratorio clínico autorizado.", "CERTIFICADO_SALUD", None, "PDF,JPG,PNG", 5),
            ("REGISTRO_MPPS", "Validación Sanitaria MPPS", "Cruce automático con la red sanitaria del MPPS.", "CERTIFICADO_SALUD", "MPPS", "PDF", 5),
            ("FICHA_CATASTRAL", "Ficha Catastral y Solvencia Municipal Vigente", "Cruce automático con Catastro Municipal de Caroní.", "SOLVENCIA_MUNICIPAL", "CATASTRO_CARONI", "PDF", 5),
            ("SOLVENCIA_FAOV", "Solvencia FAOV / BANAVIH", "Validación automática de aportes habitacionales ante BANAVIH.", "SOLVENCIA_FAOV", "BANAVIH", "PDF", 5),
            ("LIBERTAD_GRAVAMEN", "Certificación de Titularidad y Libertad de Gravamen", "Validación automática ante Registro Inmobiliario.", "TITULO_PROPIEDAD", "REG_INMOB", "PDF", 5),
            ("DOC_COMPRAVENTA_VISADO", "Documento de Compra-Venta Redactado y Visado por Abogado", "Borrador definitivo con firma y número de Inpreabogado.", "DOCUMENTO_LEGAL", None, "PDF", 5),
            ("TITULO_ANTERIOR", "Copia del Título de Propiedad Anterior", "Documento protocolizado previo del inmueble.", "TITULO_PROPIEDAD", None, "PDF", 5),
            ("COMPROBANTE_ARANCEL", "Comprobante de Pago de Aranceles y Tasas", "Recibo bancario o planilla electrónica cancelada.", "PAGO_ARANCEL", None, "PDF,JPG,PNG", 5),
            ("PLANO_MENSURA", "Plano de Mensura del Inmueble", "Levantamiento topográfico georreferenciado.", "PLANO_TECNICO", None, "PDF,JPG,PNG", 5),
            ("FINIQUITO_BANCO", "Documento de Finiquito / Liberación de Hipoteca", "Emitido por la entidad financiera acreedora.", "DOCUMENTO_LEGAL", None, "PDF", 5),
            ("CONSTANCIA_INTU", "Verificación de Poligonal Urbana INTU", "Cruce automático con el Instituto Nacional de Tierras Urbanas.", "TITULO_PROPIEDAD", "INTU", "PDF", 5),
            ("CARTA_AVAL_COMUNAL", "Aval del Comité de Tierra Urbana (CTU)", "Constancia de ocupación pacífica emitida por la comunidad.", "DOCUMENTO_LEGAL", None, "PDF,JPG,PNG", 5),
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
                "descripcion_corta": "Actualiza tu documento de identidad con validación biométrica directa sin consignar copias físicas.",
                "tiempo_estimado": "1 día hábil",
                "costo_base": "Exonerado",
                "vigencia": "10 años",
                "canal": "Pre-validación Digital + Taquilla",
                "requiere_inmueble": False,
                "requiere_cita": True,
                "version": "v2.1",
                "activo": True,
            },
        )
        r1, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t1, clave="motivo",
            defaults={"pregunta": "¿Cuál es el motivo de la renovación?", "orden": 1},
        )
        op_venc, _ = OpcionRegla.objects.update_or_create(regla=r1, valor="vencimiento", defaults={"etiqueta": "Vencimiento o deterioro", "orden": 1})
        op_ext, _ = OpcionRegla.objects.update_or_create(regla=r1, valor="extravio", defaults={"etiqueta": "Extravío o robo", "orden": 2})
        self._agregar_req(t1, req["CEDULA_SAIME"])
        self._agregar_req(t1, req["DENUNCIA_EXTRAVIO"], op_ext)
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t1, codigo="EXONERACION_CEDULA",
            defaults={"nombre": "Trámite gratuito por Ley de Identificación", "monto": Decimal("0.00"), "moneda": "VES", "es_exoneracion": True},
        )

        # 2. SENIAT - Actualización de RIF
        t2, _ = TipoTramite.objects.update_or_create(
            slug="actualizacion-rif",
            defaults={
                "institucion": instituciones["SENIAT"],
                "categoria": categorias["tributario"],
                "titulo": "Inscripción o Actualización de RIF",
                "descripcion_corta": "Actualiza tu Registro de Información Fiscal natural o jurídico con cruce automático SAIME/SENIAT.",
                "tiempo_estimado": "Inmediato (Digital)",
                "costo_base": "Exonerado",
                "vigencia": "3 años",
                "canal": "100% Digital",
                "requiere_inmueble": False,
                "requiere_cita": False,
                "version": "v1.4",
                "activo": True,
            },
        )
        r2, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t2, clave="tipo_contribuyente",
            defaults={"pregunta": "¿Qué tipo de contribuyente eres?", "orden": 1},
        )
        OpcionRegla.objects.update_or_create(regla=r2, valor="natural", defaults={"etiqueta": "Persona Natural", "orden": 1})
        op_jur, _ = OpcionRegla.objects.update_or_create(regla=r2, valor="juridico", defaults={"etiqueta": "Persona Jurídica / Empresa", "orden": 2})
        self._agregar_req(t2, req["RIF_SENIAT"])
        self._agregar_req(t2, req["ACTA_CONSTITUTIVA"], op_jur)

        # 3. SAREN - Protocolización de Título Universitario
        t3, _ = TipoTramite.objects.update_or_create(
            slug="registro-titulo-universitario",
            defaults={
                "institucion": instituciones["SAREN"],
                "categoria": categorias["registros"],
                "titulo": "Protocolización de Título Universitario",
                "descripcion_corta": "Registra tu título de educación superior ante el Registro Principal sin duplicar documentos de identidad.",
                "tiempo_estimado": "3 días hábiles",
                "costo_base": "0.15 Petro equiv.",
                "vigencia": "Permanente",
                "canal": "Pre-validación Digital + Taquilla",
                "requiere_inmueble": False,
                "requiere_cita": True,
                "version": "v3.0",
                "activo": True,
            },
        )
        self._agregar_req(t3, req["CEDULA_SAIME"])
        self._agregar_req(t3, req["VERIFICACION_SAREN"])
        self._agregar_req(t3, req["TITULO_UNIVERSITARIO"])
        self._agregar_req(t3, req["NOTAS_CERTIFICADAS"])

        # 4. MPPS - Certificado de Salud Integral
        t4, _ = TipoTramite.objects.update_or_create(
            slug="certificado-salud-integral",
            defaults={
                "institucion": instituciones["MPPS"],
                "categoria": categorias["salud"],
                "titulo": "Certificado de Salud Integral",
                "descripcion_corta": "Obtén tu certificado de salud para manipulación de alimentos o ingreso laboral con pre-validación digital.",
                "tiempo_estimado": "24 horas",
                "costo_base": "Exonerado",
                "vigencia": "1 año",
                "canal": "Pre-validación Digital + Distrito Sanitario",
                "requiere_inmueble": False,
                "requiere_cita": True,
                "version": "v1.1",
                "activo": True,
            },
        )
        self._agregar_req(t4, req["CEDULA_SAIME"])
        self._agregar_req(t4, req["REGISTRO_MPPS"])
        self._agregar_req(t4, req["EXAMENES_MEDICOS"])

        # 5. REG_INMOB - Protocolización de Compra-Venta de Inmueble (Flujo estrella multi-ente)
        t5, _ = TipoTramite.objects.update_or_create(
            slug="protocolizacion-compra-venta-inmueble",
            defaults={
                "institucion": instituciones["REG_INMOB"],
                "categoria": categorias["inmobiliario"],
                "titulo": "Protocolización de Compra-Venta de Inmueble",
                "descripcion_corta": "Protocoliza la transferencia de propiedad inmobiliaria cruzando automáticamente SENIAT, Catastro Municipal y BANAVIH.",
                "tiempo_estimado": "5 días hábiles",
                "costo_base": "Según avalúo y tipo de inmueble",
                "vigencia": "Permanente",
                "canal": "Interoperabilidad Multi-Ente + Taquilla Registral",
                "requiere_inmueble": True,
                "requiere_cita": True,
                "version": "v2.0",
                "activo": True,
            },
        )
        r5_tipo, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t5, clave="destino_inmueble",
            defaults={"pregunta": "¿Cuál es el destino del inmueble objeto de compra-venta?", "orden": 1},
        )
        op_vp, _ = OpcionRegla.objects.update_or_create(regla=r5_tipo, valor="vivienda_principal", defaults={"etiqueta": "Vivienda Principal (Exoneración parcial)", "orden": 1})
        op_com, _ = OpcionRegla.objects.update_or_create(regla=r5_tipo, valor="local_comercial", defaults={"etiqueta": "Local Comercial / Oficina", "orden": 2})

        r5_urg, _ = ReglaCondicional.objects.update_or_create(
            tipo_tramite=t5, clave="modalidad",
            defaults={"pregunta": "¿Deseas habilitación urgente de firma?", "orden": 2},
        )
        OpcionRegla.objects.update_or_create(regla=r5_urg, valor="ordinaria", defaults={"etiqueta": "Tramitación Ordinaria", "orden": 1})
        op_urg, _ = OpcionRegla.objects.update_or_create(regla=r5_urg, valor="urgente", defaults={"etiqueta": "Habilitación Urgente (48 horas)", "orden": 2})

        # 4 requisitos interoperables + 3 manuales (exactamente como el ejemplo de la especificación!)
        self._agregar_req(t5, req["RIF_SENIAT"])
        self._agregar_req(t5, req["FICHA_CATASTRAL"])
        self._agregar_req(t5, req["SOLVENCIA_FAOV"])
        self._agregar_req(t5, req["LIBERTAD_GRAVAMEN"])
        self._agregar_req(t5, req["DOC_COMPRAVENTA_VISADO"])
        self._agregar_req(t5, req["TITULO_ANTERIOR"])
        self._agregar_req(t5, req["COMPROBANTE_ARANCEL"])

        ConceptoPago.objects.update_or_create(
            tipo_tramite=t5, codigo="ARANCEL_BASE_REGISTRO",
            defaults={"nombre": "Tasa Base de Protocolización Registral", "monto": Decimal("1800.00"), "moneda": "VES", "es_exoneracion": False},
        )
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t5, codigo="EXONERACION_VIVIENDA_PRINCIPAL",
            defaults={"opcion_activadora": op_vp, "nombre": "Exoneración Parcial por Vivienda Principal", "monto": Decimal("-600.00"), "moneda": "VES", "es_exoneracion": True},
        )
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t5, codigo="RECARGO_LOCAL_COMERCIAL",
            defaults={"opcion_activadora": op_com, "nombre": "Tasa Comercial por Metro Cuadrado", "monto": Decimal("1200.00"), "moneda": "VES", "es_exoneracion": False},
        )
        ConceptoPago.objects.update_or_create(
            tipo_tramite=t5, codigo="HABILITACION_URGENTE",
            defaults={"opcion_activadora": op_urg, "nombre": "Tasa de Habilitación Urgente (48h)", "monto": Decimal("950.00"), "moneda": "VES", "es_exoneracion": False},
        )

        # 6. CATASTRO_CARONI - Emisión / Renovación de Cédula Catastral
        t6, _ = TipoTramite.objects.update_or_create(
            slug="cedula-catastral-municipal",
            defaults={
                "institucion": instituciones["CATASTRO_CARONI"],
                "categoria": categorias["inmobiliario"],
                "titulo": "Emisión y Renovación de Cédula Catastral",
                "descripcion_corta": "Obtén o actualiza la ficha catastral de tu inmueble en el Municipio Caroní con validación registral automática.",
                "tiempo_estimado": "3 días hábiles",
                "costo_base": "450 VES",
                "vigencia": "6 meses",
                "canal": "Pre-validación Digital + Taquilla Catastro",
                "requiere_inmueble": True,
                "requiere_cita": True,
                "version": "v1.2",
                "activo": True,
            },
        )
        self._agregar_req(t6, req["RIF_SENIAT"])
        self._agregar_req(t6, req["LIBERTAD_GRAVAMEN"])
        self._agregar_req(t6, req["PLANO_MENSURA"])
        self._agregar_req(t6, req["COMPROBANTE_ARANCEL"])

        # 7. REG_INMOB - Liberación de Hipoteca Inmobiliaria
        t7, _ = TipoTramite.objects.update_or_create(
            slug="liberacion-hipoteca-inmobiliaria",
            defaults={
                "institucion": instituciones["REG_INMOB"],
                "categoria": categorias["inmobiliario"],
                "titulo": "Protocolización de Liberación de Hipoteca",
                "descripcion_corta": "Registra el finiquito bancario y levanta el gravamen hipotecario sobre tu vivienda o local.",
                "tiempo_estimado": "4 días hábiles",
                "costo_base": "620 VES",
                "vigencia": "Permanente",
                "canal": "Interoperabilidad + Taquilla Registral",
                "requiere_inmueble": True,
                "requiere_cita": True,
                "version": "v1.0",
                "activo": True,
            },
        )
        self._agregar_req(t7, req["FICHA_CATASTRAL"])
        self._agregar_req(t7, req["SOLVENCIA_FAOV"])
        self._agregar_req(t7, req["FINIQUITO_BANCO"])
        self._agregar_req(t7, req["TITULO_ANTERIOR"])

        # 8. INTU - Regularización de Tierra Urbana
        t8, _ = TipoTramite.objects.update_or_create(
            slug="titulo-tierra-urbana-intu",
            defaults={
                "institucion": instituciones["INTU"],
                "categoria": categorias["vivienda"],
                "titulo": "Regularización y Título de Tierra Urbana",
                "descripcion_corta": "Tramita la adjudicación y regularización de parcela urbana con cruce automático ante Catastro y SAIME.",
                "tiempo_estimado": "15 días hábiles",
                "costo_base": "Exonerado",
                "vigencia": "Permanente",
                "canal": "Pre-validación Digital + Gerencia Estadal INTU",
                "requiere_inmueble": True,
                "requiere_cita": True,
                "version": "v1.0",
                "activo": True,
            },
        )
        self._agregar_req(t8, req["CEDULA_SAIME"])
        self._agregar_req(t8, req["CONSTANCIA_INTU"])
        self._agregar_req(t8, req["CARTA_AVAL_COMUNAL"])
        self._agregar_req(t8, req["PLANO_MENSURA"])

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

    def _seed_cuentas_y_inmuebles(
        self,
        tipos_doc: dict[str, TipoDocumentoIdentidad],
        parroquias: dict[str, Parroquia],
        roles: dict[str, RolFuncionario],
        instituciones: dict[str, Institucion],
        sedes: dict[str, Sede],
    ) -> None:
        clave_demo = "TramitesVE2026*"
        parr_cachamay = parroquias["Bolívar:Caroní:Cachamay"]
        parr_ccs = parroquias["Distrito Capital:Libertador:El Recreo"]

        dir_ciudadano = self._crear_direccion(parr_ccs, "Av. Solano López, Res. El Recreo, Piso 4, Apto 4B", "Cerca de Metro Sabana Grande")
        dir_empresa = self._crear_direccion(parr_cachamay, "Av. Guayana, Torre Empresarial Orinoco, Piso 6", "Frente al Parque La Llovizna")
        dir_inmueble_empresa = self._crear_direccion(parr_cachamay, "Urb. Villa Brasil, Manzana 14, Parcela 8", "A 200m de la Av. Atlántico")

        # 1. Ciudadano de calle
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

        # 2. Organización / Empresa Inmobiliaria
        perfil_empresa = self._crear_perfil_usuario(
            email="empresa@inmobiliaria.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.ORGANIZACION,
            tipo_doc=tipos_doc["J"],
            numero_doc="401234567",
            direccion=dir_empresa,
            telefono="+58 286-9614420",
            nombre_organizacion="Inversiones Inmobiliarias Guayana C.A.",
            firma_personal="Inversiones Guayana",
        )

        Inmueble.objects.update_or_create(
            ficha_catastral="CAT-BOL-CAR-2026-0041",
            defaults={
                "direccion": dir_inmueble_empresa,
                "propietario_perfil": perfil_empresa,
                "tipo_inmueble": Inmueble.TipoInmueble.LOCAL_COMERCIAL,
                "matricula_registral": "MAT-2024-BOL-008812",
                "area_terreno_m2": Decimal("420.00"),
                "area_construccion_m2": Decimal("310.50"),
            },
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

        # 4. Funcionario Registro Inmobiliario
        perfil_inmob = self._crear_perfil_usuario(
            email="funcionario.inmob@saren.gob.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="16987432",
            direccion=dir_empresa,
            telefono="+58 424-5550303",
            nombres="José Gregorio",
            apellidos="Salazar Rojas",
            is_staff=True,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil_inmob,
            institucion=instituciones["REG_INMOB"],
            activo=True,
            defaults={
                "sede": sedes["REG_INMOB_CARONI"],
                "rol": roles["SUPERVISOR_ENTE"],
                "codigo_empleado": "REGINMOB-089",
            },
        )

        # 5. Funcionario Catastro Caroní
        perfil_catastro = self._crear_perfil_usuario(
            email="funcionario.catastro@caroni.gob.ve",
            password=clave_demo,
            tipo_persona=Perfil.TipoPersona.NATURAL,
            tipo_doc=tipos_doc["V"],
            numero_doc="19543210",
            direccion=dir_empresa,
            telefono="+58 416-5550404",
            nombres="Luisa Fernanda",
            apellidos="Gómez Briceño",
            is_staff=True,
        )
        AsignacionFuncionario.objects.update_or_create(
            perfil=perfil_catastro,
            institucion=instituciones["CATASTRO_CARONI"],
            activo=True,
            defaults={
                "sede": sedes["CATASTRO_CARONI_SEDE"],
                "rol": roles["REVISOR_TECNICO"],
                "codigo_empleado": "CAT-CAR-118",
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
