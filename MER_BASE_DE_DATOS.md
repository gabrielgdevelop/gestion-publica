# Modelo Entidad-Relación (MER) v2.0 — 3FN Estricta, RBAC N:M y Auditoría Histórica

> **Proyecto:** TrámitesVE — Ventanilla Única Digital de Interoperabilidad Estatal (Hackathon Venezuela Innova 2026 · MinCyT)  
> **Motor:** PostgreSQL `16.16` (`postgres:16-alpine`, volumen persistente `pg_tramitesve_data`)  
> **Alcance:** Esquema completo verificado directamente contra PostgreSQL vivo en las **2 bases de datos físicas aisladas**: `db_tramitesve` (**65 tablas**, **107 FKs**, **65 PKs**, **56 UKs**) y `db_entes_federados` (**16 tablas** en 8 esquemas).

---

## 1. Arquitectura General de Persistencia (3FN / BCNF)

El modelo relacional fue normalizado para eliminar redundancias, columnas muertas y textos repetitivos, garantizando trazabilidad histórica total en auditorías futuras:

| Principio | Implementación Verificada en PostgreSQL 16 |
| :--- | :--- |
| **Bases de datos físicas** | **2 BD independientes:** `db_tramitesve` (8 esquemas de negocio + `public`) y `db_entes_federados` (8 esquemas soberanos, accesible únicamente por `gov-interop-ms` firmado con HMAC-SHA256). |
| **Total de tablas de negocio** | **81 tablas** (`65` en esquemas de dominio de `db_tramitesve` + `16` en `db_entes_federados`), excluyendo tablas del framework Django. |
| **Integridad referencial** | **107 claves foráneas (`FOREIGN KEY`)**, **65 `PRIMARY KEY`**, **56 restricciones `UNIQUE`** simples/compuestas. Todas las tablas catálogo/tipo son **tablas fijas con FK** (cero `varchar` enum repetidos). |
| **Perfiles en 3FN pura** | `identidad.perfiles` **no repite `tipo_persona`** (se deduce por `tipo_documento.tipo_persona_id`), unifica nombres/apellidos y razón social/firma personal en **exactamente 2 columnas** (`denominacion_principal`, `denominacion_secundaria`), enlaza `sexo_id → identidad.sexos` y elimina `ocr_confianza` (solo conserva `identidad_verificada_ocr`). |
| **RBAC N:M separado** | `identidad.roles_funcionario` y `identidad.permisos` viven en tablas separadas enlazadas por la tabla intermedia explícita **`identidad.roles_permisos`** (`UNIQUE(rol_id, permiso_id)`). Cero booleanos de permisos en roles. |
| **Sin columnas innecesarias** | Eliminadas `endpoint_interop` y `color_acento` de `institucional.instituciones`; `pagos.reportes_pago_movil` usa **FK real** `banco_emisor_id → pagos.bancos_sudeban.id`. |
| **Auditoría histórica total** | **7 tablas históricas Append-Only** en el esquema `historial` (prohíben `UPDATE`/`DELETE`), alimentadas automáticamente por señales en cada cambio de `SolicitudTramite`, `DocumentoSolicitud`, `CitaTaquilla`, `OrdenPago`, `Perfil`, `AsignacionFuncionario` y `TipoTramite`. |
| **Borrado lógico (Soft Delete)** | Todas las entidades operativas y catálogos heredan `TimeStampedModel` (`eliminado_en timestamptz NULL`) para impedir el borrado físico (`DELETE`). |

### Resumen por Esquema

| Base de Datos | Esquema | Tablas | Tipo de Tablas | Propósito Funcional |
| :--- | :--- | :---: | :--- | :--- |
| `db_tramitesve` | `identidad` | 12 | 6 fijas + 5 dinámicas + 1 N:M | Territorio (DPT), direcciones, `tipos_persona`, `sexos`, `tipos_documento_identidad`, `perfiles` (3FN), `permisos`, `roles_funcionario`, `roles_permisos` (N:M), `asignaciones_funcionario`. |
| `db_tramitesve` | `institucional` | 3 | 1 fija + 2 operativas | `tipos_entidad`, `instituciones` (sin columnas muertas) y `sedes`. |
| `db_tramitesve` | `catalogo` | 15 | 7 fijas + 8 configurables | `monedas`, `tipos_cobro`, `canales_atencion`, `tipos_dato_campo`, `tipos_dependencia`, `categorias_tramite`, `tipos_recaudo`, `campos_recaudo`, `requisitos`, `tipo_tramites`, reglas condicionales, conceptos de pago y prerrequisitos DAG. |
| `db_tramitesve` | `expedientes` | 10 | 3 fijas + 7 transaccionales | `estados_solicitud`, `estados_documento`, `estados_cita`, `solicitudes_tramite`, `documentos_solicitud`, `versiones_documento`, `valores_campo_documento`, `citas_taquilla`, `mensajes_expediente`, `activos_juridicos_boveda`. |
| `db_tramitesve` | `verificaciones` | 5 | 3 fijas + 2 transaccionales | `tipos_verificacion`, `resultados_verificacion`, `tipos_certificado`, `verificaciones_registro`, `certificados_emitidos`. |
| `db_tramitesve` | `pagos` | 4 | 2 fijas + 2 transaccionales | `bancos_sudeban`, `estados_orden_pago`, `ordenes_pago`, `reportes_pago_movil` (FK real `banco_emisor_id`). |
| `db_tramitesve` | `historial` | 10 | 2 fijas + 8 Append-Only | `tipos_alerta`, `severidades_alerta`, `alertas_anticorrupcion` + **7 tablas históricas inmutables** (`solicitud`, `documento`, `cita`, `orden_pago`, `perfiles`, `asignaciones_funcionario`, `tipo_tramites`). |
| `db_tramitesve` | `seguridad` | 6 | 2 fijas + 4 infraestructura | `estados_outbox`, `estados_correo`, `audit_log` (UUID Append-Only), `core_tasas_bcv` (FK `moneda_base_id`), `core_outbox_eventos`, `core_log_correos`. |
| `db_entes_federados` | 8 esquemas | 16 | 8 padrones + 8 recepciones | Padrón soberano + `recepciones_expedientes` idempotente por cada ente público. |

---

## 2. Diagramas Entidad-Relación (Mermaid `erDiagram`)

### Diagrama 1 — Identidad (3FN), Territorio, Instituciones y RBAC N:M (`roles_permisos`)
*Esquemas: `public` (referencia), `identidad` (12 tablas), `institucional` (3 tablas).*

```mermaid
erDiagram
    auth_user {
        int id PK
        varchar username UK
        varchar email
        boolean is_active
    }

    tipos_persona {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    sexos {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    tipos_documento_identidad {
        bigint id PK
        bigint tipo_persona_id FK
        varchar codigo UK
        varchar nombre
        varchar regex_validacion
        boolean activo
    }

    estados {
        bigint id PK
        varchar codigo_estado
        varchar nombre UK
    }

    municipios {
        bigint id PK
        bigint estado_id FK,UK
        varchar nombre UK
    }

    parroquias {
        bigint id PK
        bigint municipio_id FK,UK
        varchar nombre UK
    }

    direcciones {
        bigint id PK
        bigint parroquia_id FK
        varchar detalle
        varchar punto_referencia
    }

    perfiles {
        bigint id PK
        int user_id FK,UK
        bigint tipo_documento_id FK,UK
        bigint sexo_id FK
        bigint direccion_id FK
        varchar numero_documento UK
        varchar denominacion_principal
        varchar denominacion_secundaria
        varchar rif
        date fecha_nacimiento
        boolean identidad_verificada_ocr
        varchar telefono
    }

    permisos {
        bigint id PK
        varchar codigo UK
        varchar nombre
        text descripcion
    }

    roles_funcionario {
        bigint id PK
        varchar codigo UK
        varchar nombre
        text descripcion
    }

    roles_permisos {
        bigint id PK
        bigint rol_id FK,UK
        bigint permiso_id FK,UK
    }

    asignaciones_funcionario {
        bigint id PK
        bigint perfil_id FK
        bigint institucion_id FK
        bigint sede_id FK
        bigint rol_id FK
        varchar codigo_empleado
        boolean activo
    }

    tipos_entidad {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    instituciones {
        bigint id PK
        bigint tipo_entidad_id FK
        varchar siglas UK
        varchar nombre
        text descripcion
        varchar icono_lucide
        boolean soporta_interoperabilidad
        boolean activo
        boolean creado_por_master
    }

    sedes {
        bigint id PK
        bigint institucion_id FK,UK
        bigint direccion_id FK
        varchar codigo_sede
        varchar nombre UK
        varchar horario_atencion
        int capacidad_diaria_citas
        boolean activa
    }

    tipos_persona ||--o{ tipos_documento_identidad : "clasifica prefijos"
    tipos_documento_identidad ||--o{ perfiles : "define tipo persona"
    sexos ||--o{ perfiles : "sexo legal"
    auth_user ||--|| perfiles : "extiende 1:1"
    estados ||--o{ municipios : "contiene"
    municipios ||--o{ parroquias : "contiene"
    parroquias ||--o{ direcciones : "ubica"
    direcciones ||--o{ perfiles : "domicilio"
    direcciones ||--o{ sedes : "ubicacion fisica"
    tipos_entidad ||--o{ instituciones : "categoriza"
    instituciones ||--o{ sedes : "opera"
    roles_funcionario ||--o{ roles_permisos : "asocia N:M"
    permisos ||--o{ roles_permisos : "otorga N:M"
    perfiles ||--o{ asignaciones_funcionario : "ejerce cargos"
    instituciones ||--o{ asignaciones_funcionario : "adscribe"
    sedes ||--o{ asignaciones_funcionario : "asigna sede"
    roles_funcionario ||--o{ asignaciones_funcionario : "asigna rol"
```

---

### Diagrama 2 — Catálogo de Trámites, Tablas Fijas y Motor de Reglas 2026
*Esquema: `catalogo` (15 tablas) + `institucional.instituciones`.*

```mermaid
erDiagram
    instituciones {
        bigint id PK
        varchar siglas UK
    }

    categorias_tramite {
        bigint id PK
        varchar nombre UK
        varchar slug UK
        varchar icono
    }

    tipos_cobro {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    canales_atencion {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    monedas {
        bigint id PK
        varchar codigo UK
        varchar nombre
        varchar simbolo
    }

    tipos_dato_campo {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    tipos_dependencia {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    tipo_tramites {
        bigint id PK
        bigint institucion_id FK
        bigint categoria_id FK
        bigint tipo_cobro_id FK
        bigint canal_id FK
        varchar titulo
        varchar slug UK
        numeric monto_base_usd
        varchar vigencia
        boolean requiere_cita
        smallint edad_minima
        varchar version
        boolean activo
    }

    tipos_recaudo {
        bigint id PK
        varchar codigo UK
        varchar nombre
        int vigencia_dias
        boolean requiere_vencimiento
    }

    campos_recaudo {
        bigint id PK
        bigint tipo_recaudo_id FK,UK
        bigint tipo_dato_id FK
        varchar clave UK
        varchar etiqueta
        boolean requerido
        varchar regex_validacion
    }

    requisitos {
        bigint id PK
        bigint tipo_recaudo_id FK
        bigint institucion_emisora_id FK
        varchar nombre UK
        varchar formatos_permitidos
        smallint tamano_max_mb
    }

    reglas_condicionales {
        bigint id PK
        bigint tipo_tramite_id FK,UK
        varchar clave UK
        varchar pregunta
        smallint orden
    }

    opciones_regla {
        bigint id PK
        bigint regla_id FK,UK
        varchar valor UK
        varchar etiqueta
        smallint orden
    }

    tramite_requisitos {
        bigint id PK
        bigint tipo_tramite_id FK,UK
        bigint requisito_id FK,UK
        bigint opcion_activadora_id FK,UK
        boolean es_obligatorio
    }

    conceptos_pago {
        bigint id PK
        bigint tipo_tramite_id FK,UK
        bigint opcion_activadora_id FK
        bigint moneda_id FK
        varchar codigo UK
        varchar nombre
        numeric monto
        boolean es_exoneracion
    }

    cat_dependencias_grafo_dag {
        bigint id PK
        bigint tramite_origen_id FK,UK
        bigint tramite_prerrequisito_id FK,UK
        bigint tipo_dependencia_id FK
        varchar descripcion
        boolean activo
    }

    instituciones ||--o{ tipo_tramites : "gestiona"
    categorias_tramite ||--o{ tipo_tramites : "agrupa"
    tipos_cobro ||--o{ tipo_tramites : "modalidad cobro"
    canales_atencion ||--o{ tipo_tramites : "canal oficial"
    instituciones ||--o{ requisitos : "emite"
    tipos_recaudo ||--o{ campos_recaudo : "define metadatos"
    tipos_dato_campo ||--o{ campos_recaudo : "tipo dato"
    tipos_recaudo ||--o{ requisitos : "tipifica"
    tipo_tramites ||--o{ reglas_condicionales : "evalua"
    reglas_condicionales ||--o{ opciones_regla : "opciones"
    tipo_tramites ||--o{ tramite_requisitos : "exige"
    requisitos ||--o{ tramite_requisitos : "se asocia"
    opciones_regla ||--o{ tramite_requisitos : "activa condicion"
    tipo_tramites ||--o{ conceptos_pago : "aranceles"
    opciones_regla ||--o{ conceptos_pago : "condiciona"
    monedas ||--o{ conceptos_pago : "moneda legal"
    tipo_tramites ||--o{ cat_dependencias_grafo_dag : "origen"
    tipo_tramites ||--o{ cat_dependencias_grafo_dag : "prerrequisito"
    tipos_dependencia ||--o{ cat_dependencias_grafo_dag : "tipo arista"
```

---

### Diagrama 3 — Expedientes, Bóveda Once-Only, Citas y Verificaciones
*Esquemas: `expedientes` (10 tablas), `verificaciones` (5 tablas).*

```mermaid
erDiagram
    perfiles {
        bigint id PK
        varchar numero_documento
    }

    instituciones {
        bigint id PK
        varchar siglas UK
    }

    sedes {
        bigint id PK
        varchar nombre
    }

    tipo_tramites {
        bigint id PK
        varchar slug UK
    }

    tipos_recaudo {
        bigint id PK
        varchar codigo UK
    }

    requisitos {
        bigint id PK
        varchar nombre UK
    }

    campos_recaudo {
        bigint id PK
        varchar clave
    }

    estados_solicitud {
        bigint id PK
        varchar codigo UK
        varchar nombre
        boolean es_estado_final
    }

    estados_documento {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    estados_cita {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    solicitudes_tramite {
        bigint id PK
        bigint solicitante_perfil_id FK
        bigint funcionario_asignado_id FK
        bigint tipo_tramite_id FK
        bigint estado_actual_id FK
        bigint sede_asignada_id FK
        varchar codigo_expediente UK
        varchar version_tramite
        boolean prioridad_adulto_mayor
        varchar qr_token_hash UK
        varchar qr_sello_hmac
        varchar numero_registro_ente
    }

    documentos_solicitud {
        bigint id PK
        bigint solicitud_id FK,UK
        bigint requisito_id FK,UK
        bigint estado_id FK
        bigint revisado_por_perfil_id FK
        uuid documento_uuid UK
        varchar sha256_hash
        varchar sello_hmac
        smallint version_actual
        boolean inmutable
        boolean proviene_de_boveda
    }

    versiones_documento {
        bigint id PK
        bigint documento_id FK,UK
        bigint subido_por_perfil_id FK
        uuid documento_uuid UK
        smallint numero_version UK
        varchar sha256_hash
        varchar sello_hmac
    }

    valores_campo_documento {
        bigint id PK
        bigint documento_id FK,UK
        bigint campo_id FK,UK
        varchar valor
    }

    citas_taquilla {
        bigint id PK
        bigint solicitud_id FK,UK
        bigint sede_id FK
        bigint estado_cita_id FK
        bigint atendido_por_perfil_id FK
        date fecha
        varchar bloque_horario
    }

    mensajes_expediente {
        bigint id PK
        bigint solicitud_id FK
        bigint autor_perfil_id FK
        boolean es_funcionario
        text contenido
        boolean leido
    }

    activos_juridicos_boveda {
        bigint id PK
        bigint perfil_id FK
        bigint tipo_recaudo_id FK
        bigint institucion_emisora_id FK
        uuid documento_uuid UK
        varchar sha256_hash
        boolean vigente
        date fecha_vencimiento
    }

    tipos_verificacion {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    resultados_verificacion {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    tipos_certificado {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    verificaciones_registro {
        bigint id PK
        bigint solicitud_id FK
        bigint documento_id FK
        bigint tipo_verificacion_id FK
        bigint resultado_id FK
        bigint institucion_verificadora_id FK
        bigint verificado_por_perfil_id FK
        varchar codigo_verificacion
        varchar sello_hmac
    }

    certificados_emitidos {
        bigint id PK
        bigint solicitud_id FK
        bigint tipo_id FK
        uuid documento_uuid UK
        varchar verification_token UK
        varchar sello_hmac
        boolean vigente
    }

    perfiles ||--o{ solicitudes_tramite : "solicita / atiende"
    tipo_tramites ||--o{ solicitudes_tramite : "instancia"
    estados_solicitud ||--o{ solicitudes_tramite : "estado actual"
    sedes ||--o{ solicitudes_tramite : "sede asignada"
    solicitudes_tramite ||--o{ documentos_solicitud : "adjunta"
    requisitos ||--o{ documentos_solicitud : "cumple"
    estados_documento ||--o{ documentos_solicitud : "estado doc"
    documentos_solicitud ||--o{ versiones_documento : "versiona"
    documentos_solicitud ||--o{ valores_campo_documento : "metadatos"
    campos_recaudo ||--o{ valores_campo_documento : "campo"
    solicitudes_tramite ||--o| citas_taquilla : "cita 1:0..1"
    estados_cita ||--o{ citas_taquilla : "estado cita"
    sedes ||--o{ citas_taquilla : "taquilla"
    solicitudes_tramite ||--o{ mensajes_expediente : "mensajes"
    perfiles ||--o{ activos_juridicos_boveda : "boveda Once-Only"
    tipos_recaudo ||--o{ activos_juridicos_boveda : "tipo recaudo"
    instituciones ||--o{ activos_juridicos_boveda : "emite"
    solicitudes_tramite ||--o{ verificaciones_registro : "valida"
    documentos_solicitud ||--o{ verificaciones_registro : "valida doc"
    tipos_verificacion ||--o{ verificaciones_registro : "tipo verif"
    resultados_verificacion ||--o{ verificaciones_registro : "resultado"
    solicitudes_tramite ||--o{ certificados_emitidos : "certificados QR"
    tipos_certificado ||--o{ certificados_emitidos : "tipo cert"
```

---

### Diagrama 4 — Pagos (FK SUDEBAN), Seguridad y las 7 Tablas Históricas Append-Only
*Esquemas: `pagos` (4 tablas), `seguridad` (6 tablas), `historial` (10 tablas).*

```mermaid
erDiagram
    solicitudes_tramite {
        bigint id PK
        varchar codigo_expediente UK
    }

    documentos_solicitud {
        bigint id PK
        uuid documento_uuid UK
    }

    citas_taquilla {
        bigint id PK
        date fecha
    }

    perfiles {
        bigint id PK
        varchar numero_documento
    }

    asignaciones_funcionario {
        bigint id PK
        varchar codigo_empleado
    }

    tipo_tramites {
        bigint id PK
        varchar slug UK
    }

    monedas {
        bigint id PK
        varchar codigo UK
    }

    bancos_sudeban {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    estados_orden_pago {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    ordenes_pago {
        bigint id PK
        bigint solicitud_id FK
        bigint estado_id FK
        varchar codigo_orden UK
        numeric monto_usd
        numeric tasa_bcv_congelada
        numeric monto_bs
        timestamptz expira_en
        smallint intentos_fallidos
    }

    reportes_pago_movil {
        bigint id PK
        bigint orden_pago_id FK
        bigint banco_emisor_id FK,UK
        varchar numero_referencia UK
        date fecha_pago UK
        varchar telefono_emisor
        varchar cedula_titular
        numeric monto_reportado_bs
        varchar captura_sha256
        boolean conciliado
    }

    tipos_alerta {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    severidades_alerta {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    alertas_anticorrupcion {
        bigint id PK
        bigint tipo_id FK
        bigint severidad_id FK
        bigint solicitud_id FK
        bigint actor_perfil_id FK
        bigint institucion_id FK
        varchar resumen
        timestamptz creado_en
    }

    historial_estados_solicitud {
        bigint id PK
        bigint solicitud_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint actor_perfil_id FK
        timestamptz creado_en
    }

    historial_estados_documento {
        bigint id PK
        bigint documento_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint actor_perfil_id FK
        timestamptz creado_en
    }

    historial_estados_cita {
        bigint id PK
        bigint cita_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint sede_id FK
        date fecha
        timestamptz creado_en
    }

    historial_estados_orden_pago {
        bigint id PK
        bigint orden_pago_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        smallint intentos_fallidos
        timestamptz creado_en
    }

    historial_perfiles {
        bigint id PK
        bigint perfil_id FK
        bigint tipo_documento_id FK
        bigint direccion_id FK
        varchar denominacion_principal
        varchar denominacion_secundaria
        varchar motivo_cambio
        timestamptz creado_en
    }

    historial_asignaciones_funcionario {
        bigint id PK
        bigint asignacion_id FK
        bigint institucion_id FK
        bigint sede_id FK
        bigint rol_id FK
        boolean activo
        varchar motivo_cambio
        timestamptz creado_en
    }

    historial_tipo_tramites {
        bigint id PK
        bigint tipo_tramite_id FK
        bigint tipo_cobro_id FK
        bigint canal_id FK
        varchar version
        numeric monto_base_usd
        varchar motivo_cambio
        timestamptz creado_en
    }

    estados_outbox {
        bigint id PK
        varchar codigo UK
    }

    estados_correo {
        bigint id PK
        varchar codigo UK
    }

    core_tasas_bcv {
        bigint id PK
        bigint moneda_base_id FK
        numeric tasa_bs
        boolean activa
    }

    core_outbox_eventos {
        bigint id PK
        bigint estado_id FK
        varchar idempotency_key UK
        varchar ente_destino
        smallint intentos
    }

    core_log_correos {
        bigint id PK
        bigint estado_envio_id FK
        varchar plantilla
        varchar destinatario
    }

    audit_log {
        uuid id PK
        int usuario_id FK
        varchar accion
        varchar entidad
        timestamptz creado_en
    }

    solicitudes_tramite ||--o{ ordenes_pago : "genera"
    estados_orden_pago ||--o{ ordenes_pago : "estado orden"
    ordenes_pago ||--o{ reportes_pago_movil : "reporta pago"
    bancos_sudeban ||--o{ reportes_pago_movil : "banco emisor FK"
    ordenes_pago ||--o{ historial_estados_orden_pago : "historial orden"
    solicitudes_tramite ||--o{ historial_estados_solicitud : "historial solicitud"
    documentos_solicitud ||--o{ historial_estados_documento : "historial doc"
    citas_taquilla ||--o{ historial_estados_cita : "historial cita"
    perfiles ||--o{ historial_perfiles : "historial perfil"
    asignaciones_funcionario ||--o{ historial_asignaciones_funcionario : "historial cargo"
    tipo_tramites ||--o{ historial_tipo_tramites : "historial tramite"
    tipos_alerta ||--o{ alertas_anticorrupcion : "tipo alerta"
    severidades_alerta ||--o{ alertas_anticorrupcion : "severidad"
    monedas ||--o{ core_tasas_bcv : "moneda base"
    estados_outbox ||--o{ core_outbox_eventos : "estado outbox"
    estados_correo ||--o{ core_log_correos : "estado envio"
```

---

### Diagrama 5 — Base de Datos Federada Aislada (`db_entes_federados`: 8 Entes × 2 Tablas)

```mermaid
erDiagram
    saime_ciudadanos {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        varchar nombres
        varchar apellidos
        date fecha_nacimiento
        char sexo
        boolean cedula_vigente
        boolean pasaporte_activo
        boolean pasaporte_extraviado_sin_anular
    }

    seniat_contribuyentes {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        varchar rif
        varchar razon_social
        boolean activo
        boolean solvente_islr
    }

    saren_registros {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        boolean partida_nacimiento_registrada
        boolean titulo_universitario_protocolizado
        jsonb empresas_registradas
    }

    intt_conductores {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        varchar licencia_grado
        boolean licencia_vigente
        int multas_pendientes
        jsonb vehiculos
    }

    sunavi_catastro_inmuebles {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        varchar codigo_catastral
        boolean solvencia_derecho_frente
        boolean gravamenes_activos
    }

    sapi_titulares {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        jsonb marcas_registradas
        boolean en_tramite
    }

    rnc_contratistas {
        varchar documento PK
        varchar prefijo
        varchar numero_documento
        boolean habilitado_contratar
        varchar nivel_financiero
    }

    mppe_educacion_planteles {
        varchar codigo_dea PK
        varchar nombre_plantel
        varchar estado_entidad
        varchar municipio
        varchar estatus
        varchar zona_educativa_custodia
    }

    recepciones_expedientes_x8_entes {
        bigint id PK
        varchar idempotency_key UK
        varchar expediente_codigo
        varchar numero_registro_ente
        jsonb payload
        timestamptz recibido_en
    }
```

---

## 3. Catálogo Consolidado de Cambios de Normalización (v1 → v2)

1. **`identidad.perfiles` en 3FN pura:**
   - Eliminada columna redundante `tipo_persona` (el prefijo `tipo_documento_id → tipos_documento_identidad.tipo_persona_id` ya determina el tipo de persona).
   - Consolidadas las 4 columnas de nombre (`nombres`, `apellidos`, `nombre_organizacion`, `firma_personal`) en **2 columnas**: `denominacion_principal` y `denominacion_secundaria`.
   - Normalizado `sexo` como FK `sexo_id → identidad.sexos`.
   - Eliminada `ocr_confianza` (se conserva únicamente `identidad_verificada_ocr`; el score se audita en `seguridad.audit_log`).
2. **RBAC N:M real (`identidad.roles_funcionario` ↔ `identidad.roles_permisos` ↔ `identidad.permisos`):**
   - Eliminados los 7 booleanos incrustados dentro de `roles_funcionario`.
   - Creadas `identidad.permisos` (catálogo fijo) e `identidad.roles_permisos` (tabla intermedia N:M con `UNIQUE(rol_id, permiso_id)`).
3. **Eliminación de columnas muertas:**
   - Eliminadas `endpoint_interop` y `color_acento` de `institucional.instituciones`.
4. **16 nuevas tablas fijas catálogo con Foreign Key real:**
   - `identidad.tipos_persona`, `identidad.sexos`, `identidad.permisos`
   - `catalogo.monedas`, `catalogo.tipos_cobro`, `catalogo.canales_atencion`, `catalogo.tipos_dato_campo`, `catalogo.tipos_dependencia`
   - `expedientes.estados_cita`
   - `pagos.estados_orden_pago` + FK real `reportes_pago_movil.banco_emisor_id → pagos.bancos_sudeban.id`
   - `verificaciones.tipos_verificacion`, `verificaciones.resultados_verificacion`, `verificaciones.tipos_certificado`
   - `historial.tipos_alerta`, `historial.severidades_alerta`
   - `seguridad.estados_outbox`, `seguridad.estados_correo`
5. **6 nuevas tablas históricas Append-Only (7 en total en esquema `historial`):**
   - `historial.historial_estados_solicitud` *(ya existente)*
   - `historial.historial_estados_documento`
   - `historial.historial_estados_cita`
   - `historial.historial_estados_orden_pago`
   - `historial.historial_perfiles`
   - `historial.historial_asignaciones_funcionario`
   - `historial.historial_tipo_tramites`
   - Todas inmutables (`PermissionDenied` en `UPDATE`/`DELETE`) y alimentadas automáticamente mediante señales Django en cada modificación.
