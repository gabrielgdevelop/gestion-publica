import { apiAuthFetch, apiFetch } from "@/core/api/apiClient";
import type {
  CrearInmueblePayload,
  EvaluacionCasoResponse,
  Inmueble,
  SedeInstitucion,
  TramiteDetalle,
} from "../types/reglas.types";

export function obtenerDetalleTramite(slug: string): Promise<TramiteDetalle> {
  return apiFetch<TramiteDetalle>(`/tramites/${slug}/`);
}

export function evaluarCasoTramite(
  slug: string,
  respuestas: Record<string, string>
): Promise<EvaluacionCasoResponse> {
  return apiFetch<EvaluacionCasoResponse>(`/tramites/${slug}/evaluar/`, {
    method: "POST",
    body: JSON.stringify({ respuestas }),
  });
}

export function obtenerMisInmuebles(): Promise<Inmueble[]> {
  return apiAuthFetch<Inmueble[]>("/tramites/inmuebles/");
}

export function registrarInmueble(payload: CrearInmueblePayload): Promise<Inmueble> {
  return apiAuthFetch<Inmueble>("/tramites/inmuebles/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function obtenerSedesInstitucion(institucionId: string): Promise<SedeInstitucion[]> {
  return apiFetch<SedeInstitucion[]>(`/instituciones/${institucionId}/sedes/`);
}
