# MER Completo Unificado — Base de Datos `db_tramitesve`

> **Alcance:** Diagrama Entidad-Relación completo y unificado de **todas las tablas del núcleo `db_tramitesve`** (**74 tablas de negocio** distribuidas en **8 esquemas PostgreSQL 16** + `public.auth_user`) y **todas sus 124 llaves foráneas (`FK`)**, generado directamente desde `information_schema` y `pg_constraint`.
> **Exclusión explícita:** este archivo excluye la base de datos independiente de simulacro `db_entes_federados` (operada de forma aislada por el microservicio `gov-interop-ms`).

## Resumen estructural verificado en PostgreSQL 16

| Esquema | Cantidad de tablas | Rol dentro de la arquitectura |
| :--- | :---: | :--- |
| `identidad` | **15** | Identidad ciudadana 3FN/BCNF, territorio (estado/municipio/parroquia/dirección), RIF N:M, RBAC N:M y funcionarios. |
| `institucional` | **3** | Tipos de entidad, instituciones públicas (8 precargadas + creadas por Ministro Master) y sedes físicas. |
| `catalogo` | **19** | Trámites normalizados (9 FKs, 100% USD), recaudos, campos dinámicos, reglas condicionales, aranceles y grafo DAG. |
| `expedientes` | **12** | Solicitudes, documentos sin duplicación, versiones inmutables, citas, mensajería y Bóveda Digital Once-Only. |
| `verificaciones` | **5** | Registros de validación documental/interoperabilidad y certificados QR emitidos. |
| `pagos` | **4** | Bancos SUDEBAN (27), órdenes de pago con tasa BCV congelada 24h y reportes de Pago Móvil. |
| `historial` | **10** | Alertas anticorrupción y 7 tablas históricas append-only inmutables. |
| `seguridad` | **6** | Tasa BCV oficial, auditoría general UUID (append-only), Outbox transaccional y log de correos. |
| `public` *(referencia)* | **1** | `auth_user` (autenticación base enlazada 1:1 con `identidad.perfiles`). |
| **Total en MER** | **74 + 1** | **124 relaciones FK verificadas · 0 tablas de `db_entes_federados`.** |

---

## Diagrama Entidad-Relación Completo Unificado (`db_tramitesve`)

```mermaid
erDiagram
    %% ================= ESQUEMA: public (1 tabla) =================
    auth_user {
        int id PK
        varchar username UK
        varchar email
        boolean is_active
    }

    %% ================= ESQUEMA: identidad (15 tablas) =================
    asignaciones_funcionario {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo_empleado
        boolean activo
        bigint institucion_id FK
        bigint sede_id FK
        bigint perfil_id FK
        bigint rol_id FK
    }
    direcciones {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar detalle
        varchar punto_referencia
        bigint parroquia_id FK
    }
    estados {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo_estado
        varchar nombre UK
    }
    municipios {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar nombre UK
        bigint estado_id FK,UK
    }
    parroquias {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar nombre UK
        bigint municipio_id FK,UK
    }
    perfil_direcciones {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        boolean es_principal
        boolean activo
        bigint direccion_id FK,UK
        bigint perfil_id FK,UK
    }
    perfil_registros_fiscales {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        boolean es_principal
        boolean activo
        bigint perfil_id FK,UK
        bigint registro_fiscal_id FK,UK
    }
    perfiles {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar numero_documento UK
        varchar denominacion_principal
        varchar denominacion_secundaria
        date fecha_nacimiento
        boolean identidad_verificada_ocr
        varchar telefono
        int user_id FK,UK
        bigint sexo_id FK
        bigint tipo_documento_id FK,UK
    }
    permisos {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        text descripcion
    }
    registros_fiscales {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar numero_rif UK
        boolean verificado_seniat
        bigint tipo_documento_id FK,UK
    }
    roles_funcionario {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        text descripcion
    }
    roles_permisos {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        bigint permiso_id FK,UK
        bigint rol_id FK,UK
    }
    sexos {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    tipos_documento_identidad {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        varchar regex_validacion
        boolean activo
        bigint tipo_persona_id FK
    }
    tipos_persona {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }

    %% ================= ESQUEMA: institucional (3 tablas) =================
    instituciones {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar siglas UK
        varchar nombre
        text descripcion
        varchar icono_lucide
        boolean soporta_interoperabilidad
        boolean activo
        boolean creado_por_master
        bigint tipo_entidad_id FK
    }
    sedes {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo_sede
        varchar nombre UK
        varchar horario_atencion
        int capacidad_diaria_citas
        boolean activa
        bigint direccion_id FK
        bigint institucion_id FK,UK
    }
    tipos_entidad {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        text descripcion
    }

    %% ================= ESQUEMA: catalogo (19 tablas) =================
    campos_recaudo {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar clave UK
        varchar etiqueta
        boolean requerido
        varchar regex_validacion
        smallint orden
        bigint tipo_dato_id FK
        bigint tipo_recaudo_id FK,UK
    }
    canales_atencion {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    cat_dependencias_grafo_dag {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar descripcion
        boolean activo
        bigint tipo_dependencia_id FK
        bigint tramite_origen_id FK,UK
        bigint tramite_prerrequisito_id FK,UK
    }
    categorias_tramite {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar nombre UK
        varchar slug UK
        varchar icono
    }
    clasificaciones_tramite {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    conceptos_pago {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        numeric monto
        boolean es_exoneracion
        bigint moneda_id FK
        bigint opcion_activadora_id FK
        bigint tipo_tramite_id FK,UK
    }
    monedas {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        varchar simbolo
    }
    opciones_regla {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar valor UK
        varchar etiqueta
        smallint orden
        bigint regla_id FK,UK
    }
    politicas_edad {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        smallint edad_minima
        boolean requiere_mayoria_edad
        boolean permite_autorizacion_notariada
    }
    reglas_condicionales {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar clave UK
        varchar pregunta
        smallint orden
        bigint tipo_tramite_id FK,UK
    }
    requisitos {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar nombre UK
        text descripcion
        varchar formatos_permitidos
        smallint tamano_max_mb
        bigint institucion_emisora_id FK
        bigint tipo_recaudo_id FK
    }
    tiempos_estimados {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        smallint dias_habiles
    }
    tipo_tramites {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar titulo
        varchar slug UK
        text descripcion_corta
        numeric monto_base_usd
        boolean requiere_cita
        varchar version
        boolean activo
        bigint canal_id FK
        bigint categoria_id FK
        bigint clasificacion_id FK
        bigint institucion_id FK
        bigint moneda_base_id FK
        bigint politica_edad_id FK
        bigint tiempo_estimado_id FK
        bigint tipo_cobro_id FK
        bigint vigencia_id FK
    }
    tipos_cobro {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    tipos_dato_campo {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    tipos_dependencia {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    tipos_recaudo {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        int vigencia_dias
        boolean requiere_vencimiento
    }
    tramite_requisitos {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        boolean es_obligatorio
        bigint opcion_activadora_id FK,UK
        bigint requisito_id FK,UK
        bigint tipo_tramite_id FK,UK
    }
    vigencias_tramite {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        int dias_referencia
    }

    %% ================= ESQUEMA: expedientes (12 tablas) =================
    activos_juridicos_boveda {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        uuid documento_uuid UK
        varchar archivo
        varchar nombre_original
        int tamano_bytes
        varchar sha256_hash
        varchar sello_hmac
        boolean vigente
        date fecha_emision
        date fecha_vencimiento
        boolean notificado_por_vencer
        bigint institucion_emisora_id FK
        bigint perfil_id FK
        bigint algoritmo_hash_id FK
        bigint tipo_recaudo_id FK
    }
    algoritmos_hash {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    bloques_horario {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar etiqueta UK
        smallint orden
    }
    citas_taquilla {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        date fecha
        bigint atendido_por_perfil_id FK
        bigint bloque_horario_id FK
        bigint sede_id FK
        bigint estado_cita_id FK
        bigint solicitud_id FK,UK
    }
    documentos_solicitud {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        boolean inmutable
        boolean proviene_de_boveda
        date fecha_emision_doc
        date fecha_vencimiento_doc
        text observacion_revision
        bigint revisado_por_perfil_id FK
        bigint estado_id FK
        bigint requisito_id FK,UK
        bigint solicitud_id FK,UK
        bigint version_vigente_id FK
    }
    estados_cita {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    estados_documento {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    estados_solicitud {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        varchar color_ui
        boolean es_estado_final
        smallint orden
    }
    mensajes_expediente {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        boolean es_funcionario
        text contenido
        boolean leido
        bigint autor_perfil_id FK
        bigint solicitud_id FK
    }
    solicitudes_tramite {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo_expediente UK
        varchar version_tramite
        boolean prioridad_adulto_mayor
        jsonb respuestas_reglas
        jsonb version_catalogo_snapshot
        varchar qr_token_hash UK
        varchar qr_sello_hmac
        varchar numero_registro_ente
        bigint estado_actual_id FK
        bigint funcionario_asignado_id FK
        bigint sede_asignada_id FK
        bigint solicitante_perfil_id FK
        bigint tipo_tramite_id FK
    }
    valores_campo_documento {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar valor
        bigint campo_id FK,UK
        bigint documento_id FK,UK
    }
    versiones_documento {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        uuid documento_uuid UK
        smallint numero_version UK
        varchar archivo
        varchar nombre_original
        int tamano_bytes
        varchar sha256_hash
        varchar sello_hmac
        text observacion
        bigint algoritmo_hash_id FK
        bigint documento_id FK,UK
        bigint subido_por_perfil_id FK
    }

    %% ================= ESQUEMA: verificaciones (5 tablas) =================
    certificados_emitidos {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        uuid documento_uuid UK
        varchar verification_token UK
        varchar sello_hmac
        varchar sha256_pdf
        boolean vigente
        bigint solicitud_id FK
        bigint tipo_id FK
    }
    resultados_verificacion {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    tipos_certificado {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    tipos_verificacion {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    verificaciones_registro {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo_verificacion
        varchar sello_hmac
        text observacion
        jsonb evidencia
        date vigente_hasta
        bigint documento_id FK
        bigint institucion_verificadora_id FK
        bigint resultado_id FK
        bigint solicitud_id FK
        bigint tipo_verificacion_id FK
        bigint verificado_por_perfil_id FK
    }

    %% ================= ESQUEMA: pagos (4 tablas) =================
    bancos_sudeban {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        boolean activo
    }
    estados_orden_pago {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    ordenes_pago {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo_orden UK
        numeric monto_usd
        numeric tasa_bcv_congelada
        numeric monto_bs
        timestamptz expira_en
        smallint intentos_fallidos
        jsonb datos_destino_ente
        bigint estado_id FK
        bigint moneda_id FK
        bigint solicitud_id FK
        bigint tasa_bcv_ref_id FK
    }
    reportes_pago_movil {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar telefono_emisor
        varchar cedula_titular
        varchar numero_referencia UK
        date fecha_pago UK
        numeric monto_reportado_bs
        varchar captura_comprobante
        varchar captura_sha256
        boolean conciliado
        text motivo_rechazo
        bigint banco_emisor_id FK,UK
        bigint orden_pago_id FK
    }

    %% ================= ESQUEMA: historial (10 tablas) =================
    alertas_anticorrupcion {
        bigint id PK
        varchar resumen
        jsonb detalle
        timestamptz creado_en
        bigint actor_perfil_id FK
        bigint institucion_id FK
        bigint severidad_id FK
        bigint solicitud_id FK
        bigint tipo_id FK
    }
    historial_asignaciones_funcionario {
        bigint id PK
        timestamptz creado_en
        varchar codigo_empleado
        boolean activo
        varchar motivo_cambio
        bigint asignacion_id FK
        bigint institucion_id FK
        bigint perfil_id FK
        bigint rol_id FK
        bigint sede_id FK
    }
    historial_estados_cita {
        bigint id PK
        timestamptz creado_en
        date fecha
        text observacion
        bigint actor_perfil_id FK
        bigint bloque_horario_id FK
        bigint cita_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint sede_id FK
    }
    historial_estados_documento {
        bigint id PK
        timestamptz creado_en
        text observacion
        bigint actor_perfil_id FK
        bigint documento_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
    }
    historial_estados_orden_pago {
        bigint id PK
        smallint intentos_fallidos
        text observacion
        timestamptz creado_en
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint orden_pago_id FK
    }
    historial_estados_solicitud {
        bigint id PK
        text observacion
        timestamptz creado_en
        bigint actor_perfil_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint institucion_id FK
        bigint solicitud_id FK
    }
    historial_perfiles {
        bigint id PK
        timestamptz creado_en
        varchar numero_documento
        varchar denominacion_principal
        varchar denominacion_secundaria
        varchar rif
        varchar telefono
        boolean identidad_verificada_ocr
        varchar motivo_cambio
        bigint direccion_id FK
        bigint perfil_id FK
        bigint tipo_documento_id FK
    }
    historial_tipo_tramites {
        bigint id PK
        timestamptz creado_en
        varchar version
        varchar titulo
        numeric monto_base_usd
        boolean requiere_cita
        boolean activo
        varchar motivo_cambio
        bigint canal_id FK
        bigint tipo_cobro_id FK
        bigint tipo_tramite_id FK
        bigint vigencia_id FK
    }
    severidades_alerta {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
        smallint orden
    }
    tipos_alerta {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }

    %% ================= ESQUEMA: seguridad (6 tablas) =================
    audit_log {
        uuid id PK
        bigint institucion_id_ref
        inet ip_origen
        varchar accion
        varchar entidad
        varchar entidad_id
        jsonb detalle
        timestamptz creado_en
        int usuario_id FK
    }
    core_log_correos {
        bigint id PK
        varchar plantilla
        varchar destinatario
        varchar asunto
        bigint institucion_id_ref
        varchar expediente_codigo
        text error_detalle
        timestamptz creado_en
        bigint estado_envio_id FK
    }
    core_outbox_eventos {
        bigint id PK
        varchar idempotency_key UK
        varchar ente_destino
        varchar tipo_evento
        varchar entidad_origen
        varchar entidad_id
        bigint institucion_id_ref
        jsonb payload
        smallint intentos
        text ultimo_error
        jsonb respuesta_ente
        timestamptz proximo_reintento_en
        timestamptz enviado_en
        timestamptz creado_en
        timestamptz actualizado_en
        bigint estado_id FK
    }
    core_tasas_bcv {
        bigint id PK
        numeric tasa_bs
        timestamptz vigente_desde
        boolean activa
        varchar fuente
        timestamptz creado_en
        bigint moneda_base_id FK
    }
    estados_correo {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }
    estados_outbox {
        bigint id PK
        timestamptz creado_en
        timestamptz actualizado_en
        timestamptz eliminado_en
        varchar codigo UK
        varchar nombre
    }

    %% ================= RELACIONES FOREIGN KEY (124 FKs) =================
    tipos_dato_campo ||--o{ campos_recaudo : "tipo_dato_id"
    tipos_recaudo ||--o{ campos_recaudo : "tipo_recaudo_id"
    tipos_dependencia ||--o{ cat_dependencias_grafo_dag : "tipo_dependencia_id"
    tipo_tramites ||--o{ cat_dependencias_grafo_dag : "tramite_origen_id"
    tipo_tramites ||--o{ cat_dependencias_grafo_dag : "tramite_prerrequisito_id"
    monedas ||--o{ conceptos_pago : "moneda_id"
    opciones_regla |o--o{ conceptos_pago : "opcion_activadora_id"
    tipo_tramites ||--o{ conceptos_pago : "tipo_tramite_id"
    reglas_condicionales ||--o{ opciones_regla : "regla_id"
    tipo_tramites ||--o{ reglas_condicionales : "tipo_tramite_id"
    instituciones |o--o{ requisitos : "institucion_emisora_id"
    tipos_recaudo ||--o{ requisitos : "tipo_recaudo_id"
    canales_atencion ||--o{ tipo_tramites : "canal_id"
    categorias_tramite ||--o{ tipo_tramites : "categoria_id"
    clasificaciones_tramite ||--o{ tipo_tramites : "clasificacion_id"
    instituciones ||--o{ tipo_tramites : "institucion_id"
    monedas ||--o{ tipo_tramites : "moneda_base_id"
    politicas_edad ||--o{ tipo_tramites : "politica_edad_id"
    tiempos_estimados ||--o{ tipo_tramites : "tiempo_estimado_id"
    tipos_cobro ||--o{ tipo_tramites : "tipo_cobro_id"
    vigencias_tramite ||--o{ tipo_tramites : "vigencia_id"
    opciones_regla |o--o{ tramite_requisitos : "opcion_activadora_id"
    requisitos ||--o{ tramite_requisitos : "requisito_id"
    tipo_tramites ||--o{ tramite_requisitos : "tipo_tramite_id"
    algoritmos_hash |o--o{ activos_juridicos_boveda : "algoritmo_hash_id"
    instituciones |o--o{ activos_juridicos_boveda : "institucion_emisora_id"
    perfiles ||--o{ activos_juridicos_boveda : "perfil_id"
    tipos_recaudo ||--o{ activos_juridicos_boveda : "tipo_recaudo_id"
    perfiles |o--o{ citas_taquilla : "atendido_por_perfil_id"
    bloques_horario ||--o{ citas_taquilla : "bloque_horario_id"
    estados_cita ||--o{ citas_taquilla : "estado_cita_id"
    sedes ||--o{ citas_taquilla : "sede_id"
    solicitudes_tramite ||--|| citas_taquilla : "solicitud_id"
    estados_documento ||--o{ documentos_solicitud : "estado_id"
    requisitos ||--o{ documentos_solicitud : "requisito_id"
    perfiles |o--o{ documentos_solicitud : "revisado_por_perfil_id"
    solicitudes_tramite ||--o{ documentos_solicitud : "solicitud_id"
    versiones_documento |o--o{ documentos_solicitud : "version_vigente_id"
    perfiles ||--o{ mensajes_expediente : "autor_perfil_id"
    solicitudes_tramite ||--o{ mensajes_expediente : "solicitud_id"
    estados_solicitud ||--o{ solicitudes_tramite : "estado_actual_id"
    perfiles |o--o{ solicitudes_tramite : "funcionario_asignado_id"
    sedes |o--o{ solicitudes_tramite : "sede_asignada_id"
    perfiles ||--o{ solicitudes_tramite : "solicitante_perfil_id"
    tipo_tramites ||--o{ solicitudes_tramite : "tipo_tramite_id"
    campos_recaudo ||--o{ valores_campo_documento : "campo_id"
    documentos_solicitud ||--o{ valores_campo_documento : "documento_id"
    algoritmos_hash ||--o{ versiones_documento : "algoritmo_hash_id"
    documentos_solicitud ||--o{ versiones_documento : "documento_id"
    perfiles |o--o{ versiones_documento : "subido_por_perfil_id"
    perfiles |o--o{ alertas_anticorrupcion : "actor_perfil_id"
    instituciones |o--o{ alertas_anticorrupcion : "institucion_id"
    severidades_alerta ||--o{ alertas_anticorrupcion : "severidad_id"
    solicitudes_tramite |o--o{ alertas_anticorrupcion : "solicitud_id"
    tipos_alerta ||--o{ alertas_anticorrupcion : "tipo_id"
    asignaciones_funcionario ||--o{ historial_asignaciones_funcionario : "asignacion_id"
    instituciones ||--o{ historial_asignaciones_funcionario : "institucion_id"
    perfiles ||--o{ historial_asignaciones_funcionario : "perfil_id"
    roles_funcionario ||--o{ historial_asignaciones_funcionario : "rol_id"
    sedes |o--o{ historial_asignaciones_funcionario : "sede_id"
    perfiles |o--o{ historial_estados_cita : "actor_perfil_id"
    bloques_horario ||--o{ historial_estados_cita : "bloque_horario_id"
    citas_taquilla ||--o{ historial_estados_cita : "cita_id"
    estados_cita |o--o{ historial_estados_cita : "estado_anterior_id"
    estados_cita ||--o{ historial_estados_cita : "estado_nuevo_id"
    sedes ||--o{ historial_estados_cita : "sede_id"
    perfiles |o--o{ historial_estados_documento : "actor_perfil_id"
    documentos_solicitud ||--o{ historial_estados_documento : "documento_id"
    estados_documento |o--o{ historial_estados_documento : "estado_anterior_id"
    estados_documento ||--o{ historial_estados_documento : "estado_nuevo_id"
    estados_orden_pago |o--o{ historial_estados_orden_pago : "estado_anterior_id"
    estados_orden_pago ||--o{ historial_estados_orden_pago : "estado_nuevo_id"
    ordenes_pago ||--o{ historial_estados_orden_pago : "orden_pago_id"
    perfiles ||--o{ historial_estados_solicitud : "actor_perfil_id"
    estados_solicitud |o--o{ historial_estados_solicitud : "estado_anterior_id"
    estados_solicitud ||--o{ historial_estados_solicitud : "estado_nuevo_id"
    instituciones |o--o{ historial_estados_solicitud : "institucion_id"
    solicitudes_tramite ||--o{ historial_estados_solicitud : "solicitud_id"
    direcciones |o--o{ historial_perfiles : "direccion_id"
    perfiles ||--o{ historial_perfiles : "perfil_id"
    tipos_documento_identidad ||--o{ historial_perfiles : "tipo_documento_id"
    canales_atencion ||--o{ historial_tipo_tramites : "canal_id"
    tipos_cobro ||--o{ historial_tipo_tramites : "tipo_cobro_id"
    tipo_tramites ||--o{ historial_tipo_tramites : "tipo_tramite_id"
    vigencias_tramite ||--o{ historial_tipo_tramites : "vigencia_id"
    instituciones ||--o{ asignaciones_funcionario : "institucion_id"
    perfiles ||--o{ asignaciones_funcionario : "perfil_id"
    roles_funcionario ||--o{ asignaciones_funcionario : "rol_id"
    sedes |o--o{ asignaciones_funcionario : "sede_id"
    parroquias ||--o{ direcciones : "parroquia_id"
    estados ||--o{ municipios : "estado_id"
    municipios ||--o{ parroquias : "municipio_id"
    direcciones ||--o{ perfil_direcciones : "direccion_id"
    perfiles ||--o{ perfil_direcciones : "perfil_id"
    perfiles ||--o{ perfil_registros_fiscales : "perfil_id"
    registros_fiscales ||--o{ perfil_registros_fiscales : "registro_fiscal_id"
    sexos |o--o{ perfiles : "sexo_id"
    tipos_documento_identidad ||--o{ perfiles : "tipo_documento_id"
    auth_user ||--|| perfiles : "user_id"
    tipos_documento_identidad ||--o{ registros_fiscales : "tipo_documento_id"
    permisos ||--o{ roles_permisos : "permiso_id"
    roles_funcionario ||--o{ roles_permisos : "rol_id"
    tipos_persona ||--o{ tipos_documento_identidad : "tipo_persona_id"
    tipos_entidad ||--o{ instituciones : "tipo_entidad_id"
    direcciones ||--o{ sedes : "direccion_id"
    instituciones ||--o{ sedes : "institucion_id"
    estados_orden_pago ||--o{ ordenes_pago : "estado_id"
    monedas ||--o{ ordenes_pago : "moneda_id"
    solicitudes_tramite ||--o{ ordenes_pago : "solicitud_id"
    core_tasas_bcv |o--o{ ordenes_pago : "tasa_bcv_ref_id"
    bancos_sudeban ||--o{ reportes_pago_movil : "banco_emisor_id"
    ordenes_pago ||--o{ reportes_pago_movil : "orden_pago_id"
    auth_user |o--o{ audit_log : "usuario_id"
    estados_correo ||--o{ core_log_correos : "estado_envio_id"
    estados_outbox ||--o{ core_outbox_eventos : "estado_id"
    monedas ||--o{ core_tasas_bcv : "moneda_base_id"
    solicitudes_tramite ||--o{ certificados_emitidos : "solicitud_id"
    tipos_certificado ||--o{ certificados_emitidos : "tipo_id"
    documentos_solicitud |o--o{ verificaciones_registro : "documento_id"
    instituciones |o--o{ verificaciones_registro : "institucion_verificadora_id"
    resultados_verificacion ||--o{ verificaciones_registro : "resultado_id"
    solicitudes_tramite ||--o{ verificaciones_registro : "solicitud_id"
    tipos_verificacion ||--o{ verificaciones_registro : "tipo_verificacion_id"
    perfiles |o--o{ verificaciones_registro : "verificado_por_perfil_id"
```
