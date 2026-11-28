import type { Inmueble, SedeInstitucion } from "@/modules/motor-reglas/types/reglas.types";

export interface EstadoSolicitud {
  id: string;
  codigo: string;
  nombre: string;
  color_ui: string;
  es_estado_final: boolean;
  orden: number;
}

export interface EstadoDocumento {
  id: string;
  codigo: string;
  nombre: string;
}

export interface DocumentoSolicitud {
  id: string;
  requisito_id: string;
  requisito_nombre: string;
  requisito_descripcion: string;
  tipo_recaudo: string;
  formatos_permitidos: string;
  tamano_max_mb: number;
  institucion_emisora: string | null;
  estado: EstadoDocumento;
  nombre_original: string;
  tamano_bytes: number;
  sha256_hash: string;
  sello_hmac?: string;
  algoritmo_hash?: string;
  fecha_emision_doc: string | null;
  fecha_vencimiento_doc: string | null;
  observacion_revision: string;
  revisado_por: string | null;
  actualizado_en: string;
}

export interface HistorialEstado {
  id: string;
  estado_anterior: EstadoSolicitud | null;
  estado_nuevo: EstadoSolicitud;
  actor_nombre: string;
  institucion_siglas: string | null;
  observacion: string;
  creado_en: string;
}

export interface CitaTaquilla {
  id: string;
  sede: SedeInstitucion;
  fecha: string;
  bloque_horario: string;
  estado_cita:
    | "PROGRAMADA"
    | "ATENDIDA"
    | "NO_ASISTIO"
    | "REPROGRAMADA"
    | "PENDIENTE_SUPERIOR";
  atendido_por: string | null;
  requiere_autorizacion_superior?: boolean;
  motivo_plazo_largo?: string;
  creado_en: string;
}

export interface VerificacionRegistro {
  id: string;
  tipo_verificacion:
    | "CRUCE_ENTE_EMISOR"
    | "AUDITORIA_DOCUMENTAL"
    | "VERIFICACION_QR_TAQUILLA"
    | "INTEGRIDAD_CRIPTOGRAFICA";
  resultado: "VALIDA" | "OBSERVADA" | "RECHAZADA" | "EXPIRADA";
  institucion_siglas: string | null;
  verificado_por: string | null;
  codigo_verificacion: string;
  sello_hmac: string;
  observacion: string;
  vigente_hasta: string | null;
  creado_en: string;
}

export interface PagoMovilResumen {
  codigo_orden: string;
  estado_orden: string;
  monto_usd: string;
  monto_bs: string;
  tasa_bcv: string;
  reporte_id: number | null;
  banco_emisor_codigo: string | null;
  telefono_emisor: string | null;
  cedula_titular: string | null;
  numero_referencia: string | null;
  fecha_pago: string | null;
  tiene_captura: boolean;
  captura_nombre: string | null;
  conciliado?: boolean;
  motivo_rechazo?: string;
}

export interface SolicitudTramite {
  id: string;
  codigo_expediente: string;
  qr_token_hash: string;
  tramite_titulo: string;
  tramite_slug: string;
  tramite_canal?: string;
  tramite_monto_usd?: string | number;
  institucion: string;
  tipo_entidad: string;
  version_tramite: string;
  solicitante: {
    uuid: string;
    nombre: string;
    documento: string;
    tipo_persona: string;
  };
  estado_actual: EstadoSolicitud;
  sede_asignada: SedeInstitucion | null;
  inmueble: Inmueble | null;
  respuestas_reglas: Record<string, string>;
  documentos: DocumentoSolicitud[];
  historial_estados: HistorialEstado[];
  verificaciones?: VerificacionRegistro[];
  cita_taquilla: CitaTaquilla | null;
  instruccion_institucional?: string | null;
  pago_movil?: PagoMovilResumen | null;
  creado_en: string;
  actualizado_en: string;
}

export interface VerificacionQrPublica {
  valido: boolean;
  solicitud_id: string;
  codigo_expediente: string;
  estado_actual: {
    codigo: string;
    nombre: string;
    color_ui: string;
  };
  solicitante_nombre: string;
  solicitante_documento: string;
  tramite: string;
  institucion: string;
  tipo_entidad: string;
  version_reglas: string;
  documentos: {
    requisito: string;
    estado: string;
    estado_nombre: string;
    exonerado: boolean;
    sha256_hash: string;
  }[];
  cita_taquilla: CitaTaquilla | null;
  fecha_emision: string;
}
