# Modelo Entidad-Relación (MER) v3.0 — 3FN/BCNF Estricta, RBAC N:M y Auditoría Histórica

> **Proyecto:** TrámitesVE — Ventanilla Única Digital de Interoperabilidad Estatal (Hackathon Venezuela Innova 2026 · MinCyT)  
> **Motor:** PostgreSQL `16.16` (`postgres:16-alpine`, volumen persistente `pg_tramitesve_data`)  
> **Alcance:** Esquema completo de `db_tramitesve` verificado en vivo contra `information_schema`: **74 tablas de negocio** en 8 esquemas, **124 `FOREIGN KEY`**, **74 `PRIMARY KEY`**, **65 `UNIQUE`**, **566 `CHECK`**. *(La BD de simulacro `db_entes_federados` opera aislada vía `gov-interop-ms` y no forma parte del núcleo transaccional).*

---

## 1. Principios de Normalización Aplicados (3FN / BCNF)

| Dominio | Mejora Estructural Aplicada |
| :--- | :--- |
| **`identidad.perfiles` (3FN pura + Cero nulos dispersos + Inmutabilidad)** | Eliminada columna transitiva `tipo_persona` (se deduce por `tipo_documento.tipo_persona_id`); 4 campos de nombre consolidados en **2 columnas** (`denominacion_principal`, `denominacion_secundaria`); `sexo` normalizado con FK `sexo_id → identidad.sexos`; eliminadas columnas opcionales/dispersas `rif` y `direccion_id` (extraídas a tablas pivote `N:M`: **`identidad.registros_fiscales` + `identidad.perfil_registros_fiscales`** y **`identidad.perfil_direcciones`**); `tipo_documento` + `numero_documento` y `registros_fiscales` son **canónicos e inmutables** (formato único sin prefijos repetidos ni guiones, protegidos por `CHECK` y `PermissionDenied`). |
| **RBAC N:M real** | `identidad.roles_funcionario` y `identidad.permisos` en tablas separadas enlazadas por **`identidad.roles_permisos`** (`UNIQUE(rol_id, permiso_id)`). Cero booleanos de permisos en roles. |
| **`catalogo.tipo_tramites` delgado (9 FKs)** | Eliminadas `costo_base` (redundante) y `tags_busqueda` (sin uso). Extraídas tablas fijas/semi-catálogo: `vigencias_tramite`, `tiempos_estimados`, `politicas_edad` (agrupa `edad_minima`, `requiere_mayoria_edad`, `permite_autorizacion_notariada`), `clasificaciones_tramite` (reemplaza `es_evento_vida`/`es_recuperacion`), `canales_atencion`, `tipos_cobro` y `monedas` (**100% fijado en USD**). |
| **`expedientes.documentos_solicitud` dividida** | Eliminada la duplicación de 8 columnas con `versiones_documento` (`documento_uuid`, `archivo`, `nombre_original`, `tamano_bytes`, `sha256_hash`, `sello_hmac`, `algoritmo_hash`, `version_actual`). Ahora `versiones_documento` es la única dueña de archivos y hashes (con FK `algoritmo_hash_id → expedientes.algoritmos_hash`), y `documentos_solicitud` apunta con **`version_vigente_id`** a la versión activa. |
| **`expedientes.citas_taquilla` normalizada** | `estado_cita_id → expedientes.estados_cita` y `bloque_horario_id → expedientes.bloques_horario` (cero strings repetidos). |
| **`pagos` con moneda USD + soporte tributario BCV** | En `catalogo` todos los aranceles están fijados en **USD** (`catalogo.monedas`). En `pagos.ordenes_pago`, `moneda_id → catalogo.monedas` y `tasa_bcv_ref_id → seguridad.core_tasas_bcv` respaldan legalmente la conversión congelada a Bs. para Pago Móvil (SUDEBAN/BCV). `reportes_pago_movil.banco_emisor_id` apunta por FK real a `pagos.bancos_sudeban`. |
| **`institucional.instituciones` limpia** | Eliminadas columnas muertas `endpoint_interop` y `color_acento`. |
| **7 Tablas Históricas Append-Only** | Esquema `historial` inmutable (`PermissionDenied` en `UPDATE`/`DELETE`) con captura automática vía señales para `SolicitudTramite`, `DocumentoSolicitud`, `CitaTaquilla`, `OrdenPago`, `Perfil`, `AsignacionFuncionario` y `TipoTramite`. |

### Resumen por Esquema (`db_tramitesve`: 74 tablas · 124 FKs)

| Esquema | Tablas | Tablas Fijas / Catálogo | Tablas Operativas / Históricas |
| :--- | :---: | :--- | :--- |
| `identidad` | **15** | `estados`, `municipios`, `parroquias`, `tipos_persona`, `sexos`, `tipos_documento_identidad`, `permisos`, `roles_funcionario` | `direcciones`, `registros_fiscales`, `perfiles`, `perfil_registros_fiscales` (N:M), `perfil_direcciones` (N:M), `roles_permisos` (N:M), `asignaciones_funcionario` |
| `institucional` | **3** | `tipos_entidad` | `instituciones`, `sedes` |
| `catalogo` | **19** | `categorias_tramite`, `monedas`, `tipos_cobro`, `canales_atencion`, `vigencias_tramite`, `tiempos_estimados`, `politicas_edad`, `clasificaciones_tramite`, `tipos_dato_campo`, `tipos_dependencia`, `tipos_recaudo` | `tipo_tramites`, `campos_recaudo`, `requisitos`, `reglas_condicionales`, `opciones_regla`, `tramite_requisitos`, `conceptos_pago`, `cat_dependencias_grafo_dag` |
| `expedientes` | **12** | `estados_solicitud`, `estados_documento`, `estados_cita`, `bloques_horario`, `algoritmos_hash` | `solicitudes_tramite`, `documentos_solicitud`, `versiones_documento`, `valores_campo_documento`, `citas_taquilla`, `mensajes_expediente`, `activos_juridicos_boveda` |
| `verificaciones` | **5** | `tipos_verificacion`, `resultados_verificacion`, `tipos_certificado` | `verificaciones_registro`, `certificados_emitidos` |
| `pagos` | **4** | `bancos_sudeban`, `estados_orden_pago` | `ordenes_pago`, `reportes_pago_movil` |
| `historial` | **10** | `tipos_alerta`, `severidades_alerta` | `alertas_anticorrupcion` + **7 tablas históricas Append-Only** |
| `seguridad` | **6** | `estados_outbox`, `estados_correo` | `audit_log` (UUID Append-Only), `core_tasas_bcv`, `core_outbox_eventos`, `core_log_correos` |

---

## 2. Diagramas Entidad-Relación (Mermaid `erDiagram`)

### Diagrama 1 — Identidad (3FN), Territorio, Instituciones y RBAC N:M (`roles_permisos`)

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
        varchar numero_documento UK
        varchar denominacion_principal
        varchar denominacion_secundaria
        date fecha_nacimiento
        boolean identidad_verificada_ocr
        varchar telefono
    }

    registros_fiscales {
        bigint id PK
        bigint tipo_documento_id FK,UK
        varchar numero_rif UK
        boolean verificado_seniat
    }

    perfil_registros_fiscales {
        bigint id PK
        bigint perfil_id FK,UK
        bigint registro_fiscal_id FK,UK
        boolean es_principal
        boolean activo
    }

    perfil_direcciones {
        bigint id PK
        bigint perfil_id FK,UK
        bigint direccion_id FK,UK
        boolean es_principal
        boolean activo
    }

    permisos {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    roles_funcionario {
        bigint id PK
        varchar codigo UK
        varchar nombre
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
        int capacidad_diaria_citas
        boolean activa
    }

    tipos_persona ||--o{ tipos_documento_identidad : "clasifica prefijos"
    tipos_documento_identidad ||--o{ perfiles : "define tipo persona"
    tipos_documento_identidad ||--o{ registros_fiscales : "prefijo fiscal"
    sexos ||--o{ perfiles : "sexo legal"
    auth_user ||--|| perfiles : "extiende 1:1"
    estados ||--o{ municipios : "contiene"
    municipios ||--o{ parroquias : "contiene"
    parroquias ||--o{ direcciones : "ubica"
    perfiles ||--o{ perfil_direcciones : "asocia N:M"
    direcciones ||--o{ perfil_direcciones : "domicilio"
    perfiles ||--o{ perfil_registros_fiscales : "asocia N:M"
    registros_fiscales ||--o{ perfil_registros_fiscales : "RIF fiscal"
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

### Diagrama 2 — Catálogo de Trámites Normalizado (`tipo_tramites` con 9 FKs + USD)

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
    }

    tipos_cobro {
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

    canales_atencion {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    vigencias_tramite {
        bigint id PK
        varchar codigo UK
        varchar nombre
        int dias_referencia
    }

    tiempos_estimados {
        bigint id PK
        varchar codigo UK
        varchar nombre
        smallint dias_habiles
    }

    politicas_edad {
        bigint id PK
        varchar codigo UK
        smallint edad_minima
        boolean requiere_mayoria_edad
        boolean permite_autorizacion_notariada
    }

    clasificaciones_tramite {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    tipo_tramites {
        bigint id PK
        bigint institucion_id FK
        bigint categoria_id FK
        bigint tipo_cobro_id FK
        bigint moneda_base_id FK
        bigint canal_id FK
        bigint vigencia_id FK
        bigint tiempo_estimado_id FK
        bigint politica_edad_id FK
        bigint clasificacion_id FK
        varchar titulo
        varchar slug UK
        numeric monto_base_usd
        boolean requiere_cita
        varchar version
        boolean activo
    }

    tipos_recaudo {
        bigint id PK
        varchar codigo UK
        varchar nombre
        int vigencia_dias
    }

    tipos_dato_campo {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    campos_recaudo {
        bigint id PK
        bigint tipo_recaudo_id FK,UK
        bigint tipo_dato_id FK
        varchar clave UK
        varchar etiqueta
    }

    requisitos {
        bigint id PK
        bigint tipo_recaudo_id FK
        bigint institucion_emisora_id FK
        varchar nombre UK
        smallint tamano_max_mb
    }

    reglas_condicionales {
        bigint id PK
        bigint tipo_tramite_id FK,UK
        varchar clave UK
        varchar pregunta
    }

    opciones_regla {
        bigint id PK
        bigint regla_id FK,UK
        varchar valor UK
        varchar etiqueta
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
        numeric monto
        boolean es_exoneracion
    }

    tipos_dependencia {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    cat_dependencias_grafo_dag {
        bigint id PK
        bigint tramite_origen_id FK,UK
        bigint tramite_prerrequisito_id FK,UK
        bigint tipo_dependencia_id FK
        boolean activo
    }

    instituciones ||--o{ tipo_tramites : "gestiona"
    categorias_tramite ||--o{ tipo_tramites : "agrupa"
    tipos_cobro ||--o{ tipo_tramites : "modalidad cobro"
    monedas ||--o{ tipo_tramites : "fijado en USD"
    canales_atencion ||--o{ tipo_tramites : "canal oficial"
    vigencias_tramite ||--o{ tipo_tramites : "vigencia"
    tiempos_estimados ||--o{ tipo_tramites : "sla estimado"
    politicas_edad ||--o{ tipo_tramites : "politica edad"
    clasificaciones_tramite ||--o{ tipo_tramites : "clasificacion"
    instituciones ||--o{ requisitos : "emite"
    tipos_recaudo ||--o{ campos_recaudo : "metadatos"
    tipos_dato_campo ||--o{ campos_recaudo : "tipo dato"
    tipos_recaudo ||--o{ requisitos : "tipifica"
    tipo_tramites ||--o{ reglas_condicionales : "reglas"
    reglas_condicionales ||--o{ opciones_regla : "opciones"
    tipo_tramites ||--o{ tramite_requisitos : "exige"
    requisitos ||--o{ tramite_requisitos : "asocia"
    opciones_regla ||--o{ tramite_requisitos : "activa"
    tipo_tramites ||--o{ conceptos_pago : "aranceles USD"
    opciones_regla ||--o{ conceptos_pago : "condiciona"
    monedas ||--o{ conceptos_pago : "moneda"
    tipo_tramites ||--o{ cat_dependencias_grafo_dag : "origen"
    tipo_tramites ||--o{ cat_dependencias_grafo_dag : "prerrequisito"
    tipos_dependencia ||--o{ cat_dependencias_grafo_dag : "tipo arista"
```

---

### Diagrama 3 — Expedientes (`documentos_solicitud` dividida + `versiones_documento`), Citas y Verificaciones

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

    requisitos {
        bigint id PK
        varchar nombre UK
    }

    tipos_recaudo {
        bigint id PK
        varchar codigo UK
    }

    campos_recaudo {
        bigint id PK
        varchar clave
    }

    estados_solicitud {
        bigint id PK
        varchar codigo UK
        boolean es_estado_final
    }

    estados_documento {
        bigint id PK
        varchar codigo UK
    }

    estados_cita {
        bigint id PK
        varchar codigo UK
    }

    bloques_horario {
        bigint id PK
        varchar codigo UK
        varchar etiqueta UK
    }

    algoritmos_hash {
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
    }

    documentos_solicitud {
        bigint id PK
        bigint solicitud_id FK,UK
        bigint requisito_id FK,UK
        bigint estado_id FK
        bigint version_vigente_id FK
        bigint revisado_por_perfil_id FK
        boolean inmutable
        boolean proviene_de_boveda
        date fecha_emision_doc
        date fecha_vencimiento_doc
        text observacion_revision
    }

    versiones_documento {
        bigint id PK
        bigint documento_id FK,UK
        bigint algoritmo_hash_id FK
        bigint subido_por_perfil_id FK
        smallint numero_version UK
        uuid documento_uuid UK
        varchar archivo
        varchar nombre_original
        int tamano_bytes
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
        bigint bloque_horario_id FK
        bigint atendido_por_perfil_id FK
        date fecha
    }

    mensajes_expediente {
        bigint id PK
        bigint solicitud_id FK
        bigint autor_perfil_id FK
        boolean es_funcionario
        text contenido
    }

    activos_juridicos_boveda {
        bigint id PK
        bigint perfil_id FK
        bigint tipo_recaudo_id FK
        bigint institucion_emisora_id FK
        bigint algoritmo_hash_id FK
        uuid documento_uuid UK
        varchar sha256_hash
        boolean vigente
    }

    tipos_verificacion {
        bigint id PK
        varchar codigo UK
    }

    resultados_verificacion {
        bigint id PK
        varchar codigo UK
    }

    tipos_certificado {
        bigint id PK
        varchar codigo UK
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
    }

    certificados_emitidos {
        bigint id PK
        bigint solicitud_id FK
        bigint tipo_id FK
        uuid documento_uuid UK
        varchar verification_token UK
        boolean vigente
    }

    perfiles ||--o{ solicitudes_tramite : "solicita / atiende"
    tipo_tramites ||--o{ solicitudes_tramite : "instancia"
    estados_solicitud ||--o{ solicitudes_tramite : "estado"
    sedes ||--o{ solicitudes_tramite : "sede"
    solicitudes_tramite ||--o{ documentos_solicitud : "recaudos"
    requisitos ||--o{ documentos_solicitud : "requisito"
    estados_documento ||--o{ documentos_solicitud : "estado doc"
    documentos_solicitud ||--o{ versiones_documento : "historial v1..vN"
    versiones_documento ||--o| documentos_solicitud : "version_vigente"
    algoritmos_hash ||--o{ versiones_documento : "algoritmo"
    algoritmos_hash ||--o{ activos_juridicos_boveda : "algoritmo"
    documentos_solicitud ||--o{ valores_campo_documento : "metadatos"
    campos_recaudo ||--o{ valores_campo_documento : "campo"
    solicitudes_tramite ||--o| citas_taquilla : "cita 1:0..1"
    estados_cita ||--o{ citas_taquilla : "estado cita"
    bloques_horario ||--o{ citas_taquilla : "franja horaria"
    sedes ||--o{ citas_taquilla : "taquilla"
    solicitudes_tramite ||--o{ mensajes_expediente : "mensajes"
    perfiles ||--o{ activos_juridicos_boveda : "boveda"
    tipos_recaudo ||--o{ activos_juridicos_boveda : "tipo"
    instituciones ||--o{ activos_juridicos_boveda : "emite"
    solicitudes_tramite ||--o{ verificaciones_registro : "valida"
    documentos_solicitud ||--o{ verificaciones_registro : "valida doc"
    tipos_verificacion ||--o{ verificaciones_registro : "tipo"
    resultados_verificacion ||--o{ verificaciones_registro : "resultado"
    solicitudes_tramite ||--o{ certificados_emitidos : "certificados"
    tipos_certificado ||--o{ certificados_emitidos : "tipo cert"
```

---

### Diagrama 4 — Pagos (USD + Tasa BCV + FK SUDEBAN), Seguridad y 7 Tablas Históricas Append-Only

```mermaid
erDiagram
    solicitudes_tramite {
        bigint id PK
        varchar codigo_expediente UK
    }

    documentos_solicitud {
        bigint id PK
    }

    citas_taquilla {
        bigint id PK
    }

    perfiles {
        bigint id PK
    }

    asignaciones_funcionario {
        bigint id PK
    }

    tipo_tramites {
        bigint id PK
    }

    monedas {
        bigint id PK
        varchar codigo UK
    }

    core_tasas_bcv {
        bigint id PK
        bigint moneda_base_id FK
        numeric tasa_bs
        boolean activa
    }

    bancos_sudeban {
        bigint id PK
        varchar codigo UK
        varchar nombre
    }

    estados_orden_pago {
        bigint id PK
        varchar codigo UK
    }

    ordenes_pago {
        bigint id PK
        bigint solicitud_id FK
        bigint moneda_id FK
        bigint tasa_bcv_ref_id FK
        bigint estado_id FK
        varchar codigo_orden UK
        numeric monto_usd
        numeric tasa_bcv_congelada
        numeric monto_bs
        smallint intentos_fallidos
    }

    reportes_pago_movil {
        bigint id PK
        bigint orden_pago_id FK
        bigint banco_emisor_id FK,UK
        varchar numero_referencia UK
        date fecha_pago UK
        numeric monto_reportado_bs
        varchar captura_sha256
        boolean conciliado
    }

    tipos_alerta {
        bigint id PK
        varchar codigo UK
    }

    severidades_alerta {
        bigint id PK
        varchar codigo UK
    }

    alertas_anticorrupcion {
        bigint id PK
        bigint tipo_id FK
        bigint severidad_id FK
        bigint solicitud_id FK
        bigint actor_perfil_id FK
        varchar resumen
        timestamptz creado_en
    }

    historial_estados_solicitud {
        bigint id PK
        bigint solicitud_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        timestamptz creado_en
    }

    historial_estados_documento {
        bigint id PK
        bigint documento_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        timestamptz creado_en
    }

    historial_estados_cita {
        bigint id PK
        bigint cita_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        bigint bloque_horario_id FK
        timestamptz creado_en
    }

    historial_estados_orden_pago {
        bigint id PK
        bigint orden_pago_id FK
        bigint estado_anterior_id FK
        bigint estado_nuevo_id FK
        timestamptz creado_en
    }

    historial_perfiles {
        bigint id PK
        bigint perfil_id FK
        bigint tipo_documento_id FK
        bigint direccion_id FK
        varchar motivo_cambio
        timestamptz creado_en
    }

    historial_asignaciones_funcionario {
        bigint id PK
        bigint asignacion_id FK
        bigint institucion_id FK
        bigint sede_id FK
        bigint rol_id FK
        varchar motivo_cambio
        timestamptz creado_en
    }

    historial_tipo_tramites {
        bigint id PK
        bigint tipo_tramite_id FK
        bigint tipo_cobro_id FK
        bigint canal_id FK
        bigint vigencia_id FK
        varchar version
        numeric monto_base_usd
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

    core_outbox_eventos {
        bigint id PK
        bigint estado_id FK
        varchar idempotency_key UK
    }

    core_log_correos {
        bigint id PK
        bigint estado_envio_id FK
        varchar plantilla
    }

    audit_log {
        uuid id PK
        int usuario_id FK
        varchar accion
        timestamptz creado_en
    }

    monedas ||--o{ core_tasas_bcv : "moneda base"
    monedas ||--o{ ordenes_pago : "moneda USD"
    core_tasas_bcv ||--o{ ordenes_pago : "tasa BCV oficial"
    solicitudes_tramite ||--o{ ordenes_pago : "genera"
    estados_orden_pago ||--o{ ordenes_pago : "estado"
    ordenes_pago ||--o{ reportes_pago_movil : "reportes"
    bancos_sudeban ||--o{ reportes_pago_movil : "banco emisor FK"
    ordenes_pago ||--o{ historial_estados_orden_pago : "historial"
    solicitudes_tramite ||--o{ historial_estados_solicitud : "historial"
    documentos_solicitud ||--o{ historial_estados_documento : "historial"
    citas_taquilla ||--o{ historial_estados_cita : "historial"
    perfiles ||--o{ historial_perfiles : "historial"
    asignaciones_funcionario ||--o{ historial_asignaciones_funcionario : "historial"
    tipo_tramites ||--o{ historial_tipo_tramites : "historial"
    tipos_alerta ||--o{ alertas_anticorrupcion : "tipo"
    severidades_alerta ||--o{ alertas_anticorrupcion : "severidad"
    estados_outbox ||--o{ core_outbox_eventos : "estado"
    estados_correo ||--o{ core_log_correos : "estado"
```
