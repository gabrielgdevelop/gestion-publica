import { apiAuthFetch, apiFetch, obtenerTokenAcceso } from "@/core/api/apiClient";
import type {
  CitaTaquilla,
  DocumentoSolicitud,
  SolicitudTramite,
  VerificacionQrPublica,
} from "../types/expediente.types";

export function crearSolicitudTramite(
  slug: string,
  payload: {
    respuestas_reglas: Record<string, string>;
    inmueble_id?: string | null;
    sede_asignada_id?: string | null;
  }
): Promise<SolicitudTramite> {
  return apiAuthFetch<SolicitudTramite>(`/tramites/${slug}/solicitudes/`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function obtenerMisSolicitudes(): Promise<SolicitudTramite[]> {
  return apiAuthFetch<SolicitudTramite[]>("/tramites/solicitudes/");
}

export function obtenerDetalleSolicitud(solicitudId: string): Promise<SolicitudTramite> {
  return apiAuthFetch<SolicitudTramite>(`/tramites/solicitudes/${solicitudId}/`);
}

export function subirDocumentoSolicitud(
  solicitudId: string,
  requisitoId: string,
  archivo: File
): Promise<DocumentoSolicitud> {
  const formData = new FormData();
  formData.append("requisito_id", requisitoId);
  formData.append("archivo", archivo);
  return apiAuthFetch<DocumentoSolicitud>(`/tramites/solicitudes/${solicitudId}/documentos/`, {
    method: "POST",
    body: formData,
  });
}

export function agendarCitaTaquilla(
  solicitudId: string,
  payload: { sede_id: string; fecha: string; bloque_horario: string }
): Promise<CitaTaquilla> {
  return apiAuthFetch<CitaTaquilla>(`/tramites/solicitudes/${solicitudId}/cita/`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function verificarQrPublico(identificador: string): Promise<VerificacionQrPublica> {
  return apiFetch<VerificacionQrPublica>(
    `/tramites/verificar/${encodeURIComponent(identificador)}/`
  );
}

export async function descargarDocumentoSeguro(
  documentoId: string,
  nombreArchivo = "documento.pdf"
): Promise<void> {
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";
  const token = obtenerTokenAcceso();
  const res = await fetch(`${apiBase}/tramites/documentos/${documentoId}/descargar/`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "No se pudo descargar el documento de forma segura.");
  }

  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = nombreArchivo;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
