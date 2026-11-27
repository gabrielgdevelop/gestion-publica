# Guía de Pruebas Automatizadas — TrámitesVE

> **Archivo de suite maestra:** `backend/tests/test_tramitesve_master_suite.py`  
> **Configuración Pytest:** `backend/pytest.ini`  
> **Total de pruebas en la suite maestra:** **38 pruebas automatizadas (`T-01` a `T-38`)** clasificadas bajo el estándar **Small / Medium / Large** (*Software Engineering at Google*), incluyendo auditoría integral **E2E, caja blanca, caja negra, seguridad defensiva (IDOR, price tampering, anti-DoS 429, SQLi/XSS, Magic Bytes, HMAC anti-replay), alertas proactivas de vencimiento (30 días) y marco legal venezolano (doc. 72 págs.)**.

---

## 1. Requisitos previos y cómo ejecutarlas

Las pruebas se ejecutan dentro del contenedor `api-node-1` contra los servicios reales del entorno Docker (`pg-db`, `redis-edge`, `gov-interop-ms` y `mailpit`). Pytest crea y destruye automáticamente una base de datos de prueba aislada (`test_db_tramitesve`), sin borrar ni alterar los datos de desarrollo.

### 1.1 Levantar el entorno
```bash
docker compose up -d
```

### 1.2 Ejecutar toda la suite maestra (38 pruebas)
```bash
docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py
```

### 1.3 Ejecutar en modo compacto
```bash
docker compose exec -T api-node-1 pytest -q tests/test_tramitesve_master_suite.py
```

### 1.4 Ejecutar por categoría (pirámide de pruebas)
| Categoría | Comando | Qué cubre |
|---|---|---|
| **Small** (unitarias rápidas) | `docker compose exec -T api-node-1 pytest -v -m small` | Validadores puros, algoritmos (Módulo 11, DFS 3-colores), inmutabilidad ORM, normalización 3FN y catálogos FK. |
| **Medium** (integración API + BD + OCR + Redis) | `docker compose exec -T api-node-1 pytest -v -m medium` | Flujos HTTP completos, OCR OpenCV+Tesseract, Pago Móvil, Bóveda Once-Only, DAG bloqueante, RBAC multi-ente, OTP presidencial y auditoría histórica. |
| **Large** (caos y latencia de borde) | `docker compose exec -T api-node-1 pytest -v -m large` | Caída simulada de un ente federado + Outbox idempotente y verificación QR en Redis Edge `< 50 ms`. |

### 1.5 Ejecutar una prueba específica
```bash
# Ejemplo: ejecutar solo OCR (T-06) o solo bloqueo DAG (T-29)
docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py -k "t06"
docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py -k "t29"
```

### 1.6 Verificar compilación y tipado del Frontend (Next.js + TypeScript)
```bash
docker compose build frontend
# O localmente dentro de frontend/:
pnpm run build
```

---

## 2. Detalle completo de las 29 pruebas (`T-01` a `T-29`)

### A. Pruebas Small — Reglas puras, inmutabilidad y modelo 3FN

| ID | Función de prueba | Qué valida exactamente | Resultado esperado |
|---|---|---|---|
| **T-01** | `test_t01_rif_modulo_11_validator` | Algoritmo matemático oficial Módulo 11 de validación de RIF venezolano (`rif_validator.py`). | Calcula dígito verificador exacto y rechaza prefijos o dígitos inválidos. |
| **T-02** | `test_t02_capacidad_legal_edad_y_adulto_mayor` | Cálculo de `rango_edad_legal` (`0-8`, `9-15`, `16-17`, `18+`) y **Prioridad Adulto Mayor** (`F ≥ 55`, `M ≥ 60`) sobre perfiles sembrados. | `menor15 → 9-15`, `menor17 → 16-17`, `mayor57 (F)` y `mayor65 (M)` con `es_adulto_mayor = True`. |
| **T-03** | `test_t03_dag_3_color_dfs_cycle_detection` | Algoritmo DFS 3-colores (`WHITE/GRAY/BLACK`) en `dag_service.py` para detectar ciclos y autociclos en prerrequisitos. | `False` en cadenas acíclicas (`1→2→3→4`), `True` en ciclos (`1→2→3→1`) y autociclos (`5→5`). |
| **T-04** | `test_t04_append_only_immutability_audit_historial_alertas` | Blindaje *append-only* en `AuditLog` (`ImmutableQuerySet` + `save`/`delete`). | Lanza `PermissionDenied` ante `save()` de actualización, `delete()` o `.update()` masivo. |
| **T-05** | `test_t05_pk_bigint_y_document_uuid_exclusivo` | Claves primarias `BIGINT` en tablas transaccionales, separación 3FN de `DocumentoSolicitud` → `version_vigente` y `documento_uuid` exclusivo en artefactos documentales. | Verifica ausencia de columnas duplicadas en `documentos_solicitud` y `UUIDField` en `VersionDocumento`, `ActivoJuridicoBoveda` y `CertificadoEmitido`. |
| **T-26** | `test_t26_normalizacion_3fn_perfil_y_roles_permisos_nm` | Pureza 3FN en `identidad.perfiles` (cero `rif` ni `direccion_id` dispersos), pivotes `N:M` (`perfil_registros_fiscales` + `registros_fiscales` y `perfil_direcciones`), normalización canónica de RIF (FK `tipo_documento` + 9 dígitos), inmutabilidad (`PermissionDenied` al alterar `RegistroFiscal` o `Perfil.numero_documento`), ausencia de columnas muertas en `instituciones` y relación N:M estricta `roles_funcionario ↔ roles_permisos ↔ permisos`. | Verifica ausencia de columnas redundantes/dispersas, formato canónico inmutable de cédula/RIF, pivotes N:M activos y 7 permisos atómicos. |
| **T-28** | `test_t28_catalogos_fijos_con_foreign_key` | Existencia y población de todos los catálogos fijos con FK real (`TipoCobro`, `CanalAtencion`, `VigenciaTramite`, `TiempoEstimado`, `PoliticaEdad`, `ClasificacionTramite`, `BloqueHorario`, `AlgoritmoHash`, `TipoDependencia`, `EstadoOrdenPago`, `Moneda USD`, `BancoSudeban`, `ConfiguracionTasaBCV`). | Confirma 100% dolarización del catálogo y FKs reales en `TipoTramite`, `OrdenPago` y `ReportePagoMovil`. |

---

### B. Pruebas Medium — Integración API, OCR, Reglas 2026, Pagos, Bóveda, DAG y Gobernanza

| ID | Función de prueba | Qué valida exactamente | Resultado esperado |
|---|---|---|---|
| **T-06** | `test_t06_ocr_cedula_local_opencv_tesseract` | Pipeline OCR local multipase (`Pillow EXIF + OpenCV + Tesseract`) en `/api/v1/auth/verificar-cedula-ocr/`: cédula normal (`V-20.111.222`), cédula **rotada 90°** y cédula no coincidente (`V-99.888.777`). | `200 OK` (`verificado=True`) en normal y rotada 90°; `422` (`MSG_OCR_FALLIDO`) cuando no coincide. |
| **T-07** | `test_t07_dual_context_jwt_switch` | Cambio de contexto JWT (`/api/v1/auth/switch-context/`) de un funcionario del INTT entre `CIUDADANO`, `INTT` y un ente ajeno (`SAREN`). | `200` para `CIUDADANO` e `INTT`; `403 Forbidden` al intentar cambiar a `SAREN`. |
| **T-08** | `test_t08_seniat_rif_existente_bloqueo_409` | Regla SENIAT: ciudadano que ya tiene RIF intenta solicitar *Inscripción de RIF por Primera Vez*. | `409 Conflict` (`MSG_SENIAT_RIF_EXISTE`) con `accion_sugerida = recuperacion-actualizacion-rif`. |
| **T-09** | `test_t09_seniat_rif_primera_vez_elegible` | Regla SENIAT: ciudadano mayor de edad sin RIF previo evalúa *Inscripción de RIF por Primera Vez*. | `200 OK`, `elegible=True` y alerta informativa `INFO_RIF_MODULO_11`. |
| **T-10** | `test_t10_saime_pasaporte_tarifas_y_bloqueo_extraviado` | Tarifas dinámicas SAIME (`$216` ordinario adulto, `$350` habilitado 48h) y bloqueo si el ciudadano tiene pasaporte extraviado sin anular. | Montos exactos USD y `409` (`MSG_PASAPORTE_ANULACION_PREVIA`) para `pasaporte.extraviado@tramites.gob.ve`. |
| **T-11** | `test_t11_menores_15_bloqueo_y_17_licencia_juvenil` | Capacidad legal por edad: menor de 15 años bloqueado en licencia INTT; adolescente de 17 años habilitado con recaudo extra `AUTORIZACION_NOTARIADA` pero bloqueado en Constitución de Empresa. | `403` (`MSG_MENOR_BLOQUEO`) para 15 años y empresa; `200` con `AUTORIZACION_NOTARIADA` para 17 años en licencia. |
| **T-12** | `test_t12_adulto_mayor_prioridad_automatica` | Inicio de expediente por ciudadana de 57 años (`mayor57@tramites.gob.ve`). | `201 Created`, `prioridad_adulto_mayor=True` y código `TVE-...`. |
| **T-13** | `test_t13_mppe_recuperacion_plantel_cerrado_y_activo` | Diagnóstico de recuperación documental MPPE por Código DEA (`/api/v1/tramites/recuperar/diagnosticar/`): plantel cerrado (`S0987D1504`) vs plantel activo (`S0123D0101`). | Plantel cerrado enrutado gratis a Zona Educativa (`MSG_MPPE_PLANTEL_CERRADO`); plantel activo con ruta directa. |
| **T-14** | `test_t14_pago_movil_27_bancos_y_conciliacion_exitosa` | Catálogo de 27 bancos SUDEBAN, creación de `OrdenPago` con tasa BCV congelada 24h, reporte ciudadano (`REPORTADA`), bloqueo `403` a funcionario de otro ente (`INTT`) y **verificación manual por funcionario SAREN** (`CONCILIADA`). | Ciudadano recibe `estado=REPORTADA`, INTT recibe `403`, SAREN aprueba y pasa a `CONCILIADA`. |
| **T-15** | `test_t15_pago_movil_referencia_duplicada_409` | Restricción `UNIQUE(banco_emisor, numero_referencia, fecha_pago)` al intentar reutilizar la misma referencia en dos expedientes distintos. | Primer reporte `200`, segundo reporte bloqueado con `409` (`MSG_PAGO_REFERENCIA_DUPLICADA`). |
| **T-16** | `test_t16_pago_movil_orden_expirada_410` | Expiración estricta de la tasa BCV congelada pasadas 24 horas. | `410 Gone` (`MSG_PAGO_TASA_EXPIRADA`). |
| **T-17** | `test_t17_pago_movil_3_intentos_bloquea_y_alerta_inspector` | Tres intentos fallidos de conciliación de Pago Móvil (monto incorrecto). | 1° y 2° intento `400`, 3° intento `423 Locked` (`MSG_PAGO_BLOQUEADO`), crea `AlertaAnticorrupcion` (`REINTENTOS_PAGO`) y envía correo a `inspector.saren@tramites.gob.ve`. |
| **T-18** | `test_t18_boveda_versionado_v1_v2_inmutabilidad_y_autoadjunto` | Ciclo completo Once-Only: subida `v1` → rechazo → subsanación `v2` (preservando `v1`) → aprobación (inmutable + guardado en Bóveda) → intento de sobrescritura `v3` (`409`) → nuevo trámite auto-adjunta desde Bóveda. | 2 versiones históricas conservadas, `409` en sobrescritura y `auto_adjuntados_boveda >= 1` en el siguiente trámite. |
| **T-19** | `test_t19_aislamiento_cross_institucion_bloqueado_403` | Funcionario del INTT intenta aprobar un expediente del SAREN. | `403` (`MSG_SIN_PERMISO_ENTE`) y registro automático de `AlertaAnticorrupcion` (`ACCESO_CROSS_ENTE`). |
| **T-20** | `test_t20_autogestion_presidencial_otp_auditada_y_bloqueo_ordinario` | Presidente de SAREN crea un expediente propio: bloqueado por vía ordinaria (`403`), solicita OTP al correo institucional y ejecuta autogestión auditada. | `200` (`MSG_AUTOGESTION_PRESIDENTE`), crea `AuditLog` (`AUDIT_EXECUTIVE_SELF_ACTION`) y notifica a Inspectoría y Ministro Master. |
| **T-21** | `test_t21_inspector_solo_lectura_y_ministro_master_minia_y_dag` | Inspector lee alertas/auditoría pero no puede aprobar (`403`); Ministro Master no puede aprobar expedientes (`403`), crea institución `MINIA` + trámite en vivo y rechaza ciclo DAG. | `200/201` en gobernanza Master, `403` en aprobaciones y `400` (`ERR_CICLO_DAG_DETECTADO`) al intentar ciclo. |
| **T-22** | `test_t22_zero_cross_institution_email_leak_assertion` | Blindaje del `NotificationDispatcher` para impedir enviar correos de SAREN a un funcionario del INTT. | Lanza `PermissionDenied` garantizando cero fugas de información entre ministerios. |
| **T-23** | `test_t23_notificar_vencimientos_command` | Comando de gestión `python manage.py notificar_vencimientos` sobre documentos de bóveda próximos a vencer. | Genera registro y envío en `LogCorreo` (`vencimiento_documento_boveda`). |
| **T-27** | `test_t27_tablas_historicas_append_only_automaticas` | Señales automáticas (`signals.py`) que registran snapshots inmutables en `historial.*` al modificar `Perfil`, `TipoTramite` y `AsignacionFuncionario`. | Incrementa conteo histórico automáticamente y lanza `PermissionDenied` al intentar editar o borrar un registro histórico. |
| **T-29** | `test_t29_bloqueo_logico_dag_cedula_partida_y_notas` | Bloqueo lógico real del grafo DAG: sin cédula verificada bloquea RIF y Partida SAREN (`409`); con cédula pero sin Partida bloquea Notas/Título MPPE (`409`, tanto en `/autoevaluar/` como en `/solicitudes/`); al resguardar Partida en Bóveda desbloquea Notas (`200`). | Garantiza el orden lógico `Cédula → Partida de Nacimiento → Notas Certificadas` y `Cédula → RIF` sin posibilidad de bypass por API. |
| **T-30** | `test_t30_cita_mayor_un_anio_superior_y_registro_doc_en_ente_federado` | (1) Al aprobar un documento al 100% (`PARTIDA_NACIMIENTO`), se sincroniza vía Outbox hacia `db_entes_federados` (`saren.registros`) y queda consultable en `gov-interop-ms`. (2) Si un funcionario propone una cita `> 1 año`, exige motivo, queda `PENDIENTE_SUPERIOR`, bloquea autoaprobación (`403`) y el superior (`JEFE_SEDE_DIRECTOR`) aprueba o corrige la fecha dentro del Backoffice. | Confirma registro real en BD de entes federados y control jerárquico anti-retrasos mayores a 1 año. |
| **T-31** | `test_t31_bounded_least_busy_wip_limit_backpressure_y_pull` | **Bounded Least-Busy con WIP Limit y Backpressure:** con tope `MAX_EXPEDIENTES_ABIERTOS_POR_FUNCIONARIO = 2`, asigna solo 2 expedientes al funcionario y retiene el 3.º (regular) y 4.º (Adulto Mayor) en la cola institucional (`funcionario_asignado=None`). Al cerrar el #1 (`FINALIZADA`), el Pull automático con `SKIP LOCKED` asigna primero al Adulto Mayor (#4). | Garantiza cero sobrecarga de funcionarios, cola de desborde sin secuestro de expedientes y prioridad real para Adulto Mayor al drenar cupos. |
| **T-32** | `test_t32_seguridad_idor_price_tampering_y_self_booking` | **Caja Negra (IDOR + Price Tampering + Auto-cita):** Ciudadano B intenta leer expediente, PDF, documento y orden de pago de Ciudadano A (`403`); Ciudadano A intenta manipular `monto_usd: "0.01"` en un trámite de \$25 (el servidor cobra \$25.00 exactos); Ciudadano A intenta auto-agendar cita por API (`403`). | Confirma aislamiento total entre ciudadanos, cálculo arancelario 100% del lado servidor y bloqueo de bypass de citas. |
| **T-33** | `test_t33_seguridad_archivos_magic_bytes_pdf_js_tamano_y_traversal` | **Seguridad de Archivos:** rechaza `.pdf` con Magic Bytes de ejecutable (`MZ`), PDF con `/JavaScript` activo y archivos `> 5 MB` (`400`); valida sanitización anti-Path Traversal Unix (`../../`) y Windows (`..\\..\\`). | Cero archivos falsificados, cero scripts activos en PDF, protección anti-DoS de disco y cero traversal. |
| **T-34** | `test_t34_seguridad_jwt_revocado_hmac_replay_sqli_xss_y_open_redirect` | **Seguridad Cripto/Web:** reutilización de JWT tras logout (`401` vía blacklist Redis), `gov-interop-ms` sin HMAC (`401`), timestamp expirado `> 300s` (`401`) y firma adulterada (`403`); SQLi en buscador (`200` sin daño), XSS escapado en correos y bloqueo de `origin=javascript:` en QR. | Confirma revocación instantánea, anti-replay HMAC, parametrización ORM, escape HTML y anti-Open-Redirect. |
| **T-35** | `test_t35_anti_dos_rate_limiting_auth_burst_429` | **Anti-DoS / Throttling:** ráfaga superior a `20 req/min` (`auth_burst`) contra `POST /api/v1/auth/login/`. | Dispara `429 Too Many Requests` frenando fuerza bruta y saturación. |
| **T-36** | `test_t36_marco_legal_venezuela_doc_72_paginas` | **Marco Legal Venezuela (Doc. 72 págs.):** Módulo 11 oficial con Digitel (`J-30468971-3`) y SENIAT (`G-20000303-0`); SAREN Providencia 002 Art. 6 (PyME exonerada `\$0.00` vs C.A. `\$120.00`); SAIME Pasaporte vigencia 5 años (`< 12`) vs 10 años (`18+`) y alerta Centro Simón Bolívar en Habilitado 48h (`\$350`); Pago Móvil rechaza prefijo móvil no venezolano y fechas futuras (`400`). | Valida apego estricto al ordenamiento jurídico venezolano 2026. |
| **T-38** | `test_t38_alertas_vencimiento_30_dias_idempotencia_once_only_y_renovacion` | **Alertas Proactivas de Vencimiento (30 días):** valida clasificación `VIGENTE` (`> 30d`, sin alerta), `POR_VENCER` (`≤ 30d`, alerta + enlace de renovación) y `VENCIDO` (`< 0d`, alerta + bloqueo de auto-adjunto Once-Only); confirma envío de correo exactamente 1 vez (`SELECT FOR UPDATE SKIP LOCKED` + idempotencia ante re-consultas y comando batch) y reseteo automático de `notificado_por_vencer=False` + recálculo de vencimiento al aprobar la renovación. | Garantiza aviso oportuno a 30 días sin spam, bloqueo de documentos vencidos en Once-Only y reinicio limpio tras renovar. |

---

### C. Pruebas Large — Resiliencia ante caos, QR ISO 18004 en Redis Edge y E2E Completo

| ID | Función de prueba | Qué valida exactamente | Resultado esperado |
|---|---|---|---|
| **T-24** | `test_t24_chaos_outbox_resilience_and_idempotent_retry` | Tumba `SAREN` en `gov-interop-ms` (`/_chaos/toggle/SAREN`), aprueba expediente (queda `EventoOutbox` en `FALLIDO`), levanta `SAREN` y reintenta dos veces el mismo evento. | Primer reintento sincroniza (`ENVIADO`), segundo reintento retorna `idempotent_replay=True` con el mismo número de registro (cero duplicados). |
| **T-25** | `test_t25_redis_qr_polimorfico_sub_50ms` | (1) Consulta pública de verificación QR (`/api/verificar/<token>/`) servida desde caché `REDIS_EDGE` en `< 50 ms`. (2) Descarga `GET /api/v1/tramites/verificar/<token>/qr/?origin=https://tramites.gob.ve` y **decodifica el PNG real ISO/IEC 18004 con `cv2.QRCodeDetector().detectAndDecode()`**. | `200 OK`, `origen_consulta == "REDIS_EDGE"`, latencia `< 50 ms`, PNG válido y URL decodificada idéntica a `https://tramites.gob.ve/verificar/<token>`. |
| **T-37** | `test_t37_e2e_ciclo_completo_y_caja_blanca_maquina_estados` | **E2E + Caja Blanca FSM:** ciclo completo `Iniciar → Subir PDF → Pago Móvil → Conciliación → Aprobación 100% docs → PREVALIDADA_QR → Cita → Taquilla → APROBADO → FINALIZADA`, verificando bloqueo de saltos ilegales (`BORRADOR → FINALIZADA`), inmutabilidad en estado final, invalidación automática de caché Redis QR (`FINALIZADA` visible al instante) y descarga del PDF oficial. | Todo el flujo de punta a punta cierra en `FINALIZADA` con PDF y QR sincronizados al instante y FSM blindada. |

### Cómo probar el Código QR ISO/IEC 18004 manualmente y por automatización
- **Prueba automatizada (`T-25`):**
  ```bash
  docker compose exec -T api-node-1 pytest -v tests/test_tramitesve_master_suite.py -k "t25"
  ```
- **Prueba manual con cámara móvil:**
  1. Abre cualquier expediente en `/mi-panel` → pestaña **Comprobante QR** (o descarga el **PDF oficial**).
  2. Apunta la cámara de cualquier teléfono iOS/Android al QR: abre al instante `<origen>/verificar/<qr_token_hash>`.
  3. Verifica también el endpoint directo del PNG: `curl -I "http://localhost:8080/api/v1/tramites/verificar/<CODIGO_EXPEDIENTE>/qr/?origin=http://localhost:3000"` (`HTTP 200`, `Content-Type: image/png`).

---

## 3. Usuarios de prueba sembrados (`seed_data`)

Contraseña común para cuentas demo: **`Demo2026!`**

| Correo | Rol / Perfil | Uso principal en pruebas |
|---|---|---|
| `ciudadano.con.rif@tramites.gob.ve` | Ciudadano (adulto con RIF) | Pasaporte, SAREN, Pago Móvil, Bóveda, Bloqueo RIF existente (`T-08`, `T-10`, `T-14`..`T-19`). |
| `ciudadano.sin.rif@tramites.gob.ve` | Ciudadano (adulto sin RIF) | Elegible para inscripción RIF (`T-09`). |
| `pasaporte.extraviado@tramites.gob.ve` | Ciudadano con pasaporte extraviado | Bloqueo previo a anulación de serial (`T-10`). |
| `menor15@tramites.gob.ve` | Menor de 15 años | Bloqueo por edad en licencia y empresa (`T-11`). |
| `menor17@tramites.gob.ve` | Adolescente de 17 años | Licencia juvenil con autorización notariada (`T-11`). |
| `mayor57@tramites.gob.ve` / `mayor65@tramites.gob.ve` | Adultos mayores (F≥55, M≥60) | Prioridad automática Adulto Mayor (`T-02`, `T-12`). |
| `func.saime@tramites.gob.ve` … `func.mppe@tramites.gob.ve` | Funcionarios de los 8 entes | Revisión documental, validación de pagos, citas, aislamiento multi-ente. |
| `jefe.saren@tramites.gob.ve` | Jefe de Sede SAREN | Aprobación de recaudos, validación de Pago Móvil, Outbox, versionado. |
| `presidente.saren@tramites.gob.ve` | Presidente de Institución | Autogestión ejecutiva auditada por OTP (`T-20`). |
| `inspector.saren@tramites.gob.ve` | Inspector de Investigaciones | Solo lectura de alertas anticorrupción y auditoría (`T-21`). |
| `ministro.master@tramites.gob.ve` | Ministro Master | Crear instituciones, crear trámites y configurar prerrequisitos DAG (`T-21`). |
