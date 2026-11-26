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
