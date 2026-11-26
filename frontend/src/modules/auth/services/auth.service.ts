import { apiFetch } from "@/core/api/apiClient";
import type {
  AuthResponse,
  IniciarRegistroPayload,
  TipoDocumento,
  UbicacionItem,
} from "../types/auth.types";

export function obtenerTiposDocumento(): Promise<TipoDocumento[]> {
  return apiFetch<TipoDocumento[]>("/auth/tipos-documento/");
}

export function obtenerEstados(): Promise<UbicacionItem[]> {
  return apiFetch<UbicacionItem[]>("/auth/ubicaciones/estados/");
}

export function obtenerMunicipios(estadoId: string): Promise<UbicacionItem[]> {
  return apiFetch<UbicacionItem[]>(`/auth/ubicaciones/estados/${estadoId}/municipios/`);
}

export function obtenerParroquias(municipioId: string): Promise<UbicacionItem[]> {
  return apiFetch<UbicacionItem[]>(`/auth/ubicaciones/municipios/${municipioId}/parroquias/`);
}

export function iniciarRegistroCiudadano(
  payload: IniciarRegistroPayload
): Promise<{ detail: string; email: string }> {
  return apiFetch<{ detail: string; email: string }>("/auth/registro/iniciar/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function confirmarRegistroCiudadano(
  email: string,
  codigo: string
): Promise<AuthResponse> {
  return apiFetch<AuthResponse>("/auth/registro/confirmar/", {
    method: "POST",
    body: JSON.stringify({ email, codigo }),
  });
}

export function iniciarSesionPorCorreo(
  email: string,
  password: string
): Promise<AuthResponse> {
  return apiFetch<AuthResponse>("/auth/login/", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}