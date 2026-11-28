import { apiAuthFetch, apiFetch } from "@/core/api/apiClient";
import type { TramiteDetalle } from "@/modules/motor-reglas/types/reglas.types";
import type {
  DocumentoSolicitud,
  SolicitudTramite,
} from "@/modules/prevalidacion/types/expediente.types";
import type {
  FiltrosBackoffice,
  TipoEntidadCatalogo,
  VersionarTramitePayload,
} from "../types/backoffice.types";

export function listarSolicitudesBackoffice(
  filtros: FiltrosBackoffice = {}
): Promise<SolicitudTramite[]> {
  const params = new URLSearchParams();
  if (filtros.q) params.set("q", filtros.q);
  if (filtros.estado) params.set("estado", filtros.estado);
  if (filtros.tipo_entidad) params.set("tipo_entidad", filtros.tipo_entidad);
  if (filtros.institucion) params.set("institucion", filtros.institucion);
  const qs = params.toString() ? `?${params.toString()}` : "";
  return apiAuthFetch<SolicitudTramite[]>(`/tramites/backoffice/solicitudes/${qs}`);
}

export function obtenerDetalleBackoffice(solicitudId: string): Promise<SolicitudTramite> {
  return apiAuthFetch<SolicitudTramite>(`/tramites/backoffice/solicitudes/${solicitudId}/`);
}

export function revisarDocumentoBackoffice(
  documentoId: string,
  estado_codigo: "EN_REVISION" | "APROBADO" | "RECHAZADO" | "VENCIDO",
  observacion = ""
): Promise<DocumentoSolicitud> {
  return apiAuthFetch<DocumentoSolicitud>(
    `/tramites/backoffice/documentos/${documentoId}/revisar/`,
    {
      method: "PATCH",
      body: JSON.stringify({ estado_codigo, observacion }),
    }
  );
}

export function cambiarEstadoExpedienteBackoffice(
  solicitudId: string,
  estado_codigo: string,
  observacion = ""
): Promise<SolicitudTramite> {
  return apiAuthFetch<SolicitudTramite>(
    `/tramites/backoffice/solicitudes/${solicitudId}/estado/`,
    {
      method: "POST",
      body: JSON.stringify({ estado_codigo, observacion }),
    }
  );
}

export function versionarTramiteBackoffice(
  slug: string,
  payload: VersionarTramitePayload
): Promise<TramiteDetalle> {
  return apiAuthFetch<TramiteDetalle>(`/tramites/backoffice/tramites/${slug}/versionar/`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listarTiposEntidad(): Promise<TipoEntidadCatalogo[]> {
  return apiFetch<TipoEntidadCatalogo[]>("/instituciones/tipos-entidad/");
}

export interface EventoOutboxItem {
  id: number;
  idempotency_key: string;
  ente_destino: string;
  tipo_evento: string;
  estado: "PENDIENTE" | "ENVIADO" | "FALLIDO" | string;
  intentos: number;
  ultimo_error: string;
  respuesta_ente: Record<string, unknown> | null;
  enviado_en: string | null;
  creado_en: string;
}

export function listarEventosOutbox(): Promise<{ eventos: EventoOutboxItem[] }> {
  return apiAuthFetch<{ eventos: EventoOutboxItem[] }>("/tramites/backoffice/outbox/");
}

export function reintentarEventoOutbox(eventoId: number): Promise<{
  id: number;
  estado: string;
  intentos: number;
  respuesta_ente: Record<string, unknown> | null;
  ultimo_error: string;
}> {
  return apiAuthFetch(`/tramites/backoffice/outbox/${eventoId}/reintentar/`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function solicitarOtpEjecutivo(
  solicitudId: string
): Promise<{ ok: boolean; detail: string }> {
  return apiAuthFetch(`/tramites/backoffice/expedientes/${solicitudId}/solicitar-otp-ejecutivo/`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function ejecutarAutogestionEjecutiva(
  solicitudId: string,
  otp_codigo: string,
  justificacion: string
): Promise<{
  ok?: boolean;
  codigo_expediente?: string;
  estado?: string;
  alerta_anticorrupcion_id?: number;
  detail?: string;
}> {
  return apiAuthFetch(`/tramites/backoffice/expedientes/${solicitudId}/autogestion-ejecutiva/`, {
    method: "POST",
    body: JSON.stringify({ otp_codigo, justificacion }),
  });
}

export function verificarPagoMovilBackoffice(
  codigoOrden: string,
  aprobar: boolean,
  observacion = ""
): Promise<{
  ok: boolean;
  estado: string;
  codigo_orden: string;
  conciliado: boolean;
  mensaje?: string;
}> {
  return apiAuthFetch(`/pagos/ordenes/${encodeURIComponent(codigoOrden)}/verificar/`, {
    method: "POST",
    body: JSON.stringify({ aprobar, observacion }),
  });
}

export function agendarCitaBackoffice(
  solicitudId: string,
  payload: {
    sede_id: string;
    fecha: string;
    bloque_horario: string;
    observacion?: string;
  }
): Promise<SolicitudTramite> {
  return apiAuthFetch<SolicitudTramite>(
    `/tramites/backoffice/solicitudes/${solicitudId}/cita/`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export function autorizarCitaSuperiorBackoffice(
  solicitudId: string,
  payload: {
    aprobar: boolean;
    nueva_fecha?: string;
    nuevo_bloque_horario?: string;
    observacion?: string;
  }
): Promise<SolicitudTramite> {
  return apiAuthFetch<SolicitudTramite>(
    `/tramites/backoffice/solicitudes/${solicitudId}/cita/autorizar/`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}
