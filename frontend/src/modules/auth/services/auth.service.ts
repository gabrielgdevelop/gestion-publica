import { apiAuthFetch, apiFetch } from "@/core/api/apiClient";
import type {
  ActualizarDireccionPayload,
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

export function obtenerMiSesion(): Promise<{ usuario: UsuarioSesion }> {
  return apiAuthFetch<{ usuario: UsuarioSesion }>("/auth/me/");
}

export function actualizarMiDireccion(
  payload: ActualizarDireccionPayload
): Promise<{ usuario: UsuarioSesion }> {
  return apiAuthFetch<{ usuario: UsuarioSesion }>("/auth/mi-direccion/", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function actualizarMiPerfil(payload: {
  nombres?: string;
  apellidos?: string;
  nombre_organizacion?: string;
  firma_personal?: string;
  telefono?: string;
  fecha_nacimiento?: string | null;
  sexo?: "M" | "F" | "";
  rif?: string;
}): Promise<{ usuario: UsuarioSesion }> {
  return apiAuthFetch<{ usuario: UsuarioSesion }>("/auth/mi-perfil/", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function iniciarCambioCorreoOtp(payload: {
  password_actual: string;
  nuevo_email: string;
}): Promise<{ detail: string; nuevo_email: string }> {
  return apiAuthFetch<{ detail: string; nuevo_email: string }>("/auth/seguridad/correo/iniciar/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function confirmarCambioCorreoOtp(
  codigo: string
): Promise<{ usuario: UsuarioSesion }> {
  return apiAuthFetch<{ usuario: UsuarioSesion }>("/auth/seguridad/correo/confirmar/", {
    method: "POST",
    body: JSON.stringify({ codigo }),
  });
}

export function cambiarPasswordCuenta(payload: {
  password_actual: string;
  nueva_password: string;
}): Promise<{ detail: string }> {
  return apiAuthFetch<{ detail: string }>("/auth/seguridad/password/", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function solicitarRecuperacionClave(
  email: string
): Promise<{ ok: boolean; email: string; nombre_enmascarado: string; detail: string }> {
  return apiFetch("/auth/recuperar-clave/solicitar/", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function confirmarRecuperacionClave(payload: {
  email: string;
  codigo: string;
  nueva_password: string;
  confirmar_password: string;
}): Promise<{ ok: boolean; detail: string }> {
  return apiFetch("/auth/recuperar-clave/confirmar/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function buscarCuentaRecuperacion(email: string): Promise<{
  existe: boolean;
  email: string;
  nombre_enmascarado: string;
  tiene_telefono: boolean;
  telefono_enmascarado: string | null;
  metodo_sugerido: "telefono" | "ultima_clave";
  detail: string;
}> {
  return apiFetch("/auth/recuperar-cuenta/buscar/", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function verificarAccesoRecuperacion(payload: {
  email: string;
  metodo: "telefono" | "ultima_clave" | "otp_correo";
  telefono?: string;
  ultima_password?: string;
}): Promise<{ ok: boolean; email: string; requiere_otp: boolean; detail: string }> {
  return apiFetch("/auth/recuperar-cuenta/verificar/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function completarRecuperacionCuenta(payload: {
  email: string;
  codigo?: string;
  nueva_password: string;
  confirmar_password: string;
}): Promise<AuthResponse> {
  return apiFetch<AuthResponse>("/auth/recuperar-cuenta/restablecer/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
