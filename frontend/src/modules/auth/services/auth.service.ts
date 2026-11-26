import { apiAuthFetch, apiFetch } from "@/core/api/apiClient";
import type {
  AuthResponse,
  IniciarRegistroPayload,
  TipoDocumento,
  TipoPersona,
  UbicacionItem,
  UsuarioSesion,
} from "../types/auth.types";

export function obtenerTiposDocumento(tipoPersona?: TipoPersona): Promise<TipoDocumento[]> {
  const qs = tipoPersona ? `?tipo_persona=${tipoPersona}` : "";
  return apiFetch<TipoDocumento[]>(`/auth/tipos-documento/${qs}`);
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

export interface IniciarRegistroResponse {
  detail: string;
  email: string;
  enviado_por_correo?: boolean;
  codigo_verificacion_local?: string;
}

export function iniciarRegistroCiudadano(
  payload: IniciarRegistroPayload
): Promise<IniciarRegistroResponse> {
  return apiFetch<IniciarRegistroResponse>("/auth/registro/iniciar/", {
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

export function obtenerMiSesion(): Promise<{ usuario: UsuarioSesion }> {
  return apiAuthFetch<{ usuario: UsuarioSesion }>("/auth/me/");
}
