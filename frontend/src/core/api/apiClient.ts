import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export const SESION_EVENTO = "tramitesve:sesion-cambiada";

const MENSAJE_SESION_EXPIRADA =
  "Tu sesión venció. Inicia sesión nuevamente para continuar.";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function obtenerTokenAcceso(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

function obtenerTokenRefresh(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("refresh_token");
}

export function obtenerUsuarioGuardado(): UsuarioSesion | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("usuario_sesion");
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UsuarioSesion;
  } catch {
    localStorage.removeItem("usuario_sesion");
    return null;
  }
}

export function guardarSesion(access: string, refresh: string, usuario: UsuarioSesion): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
  localStorage.setItem("usuario_sesion", JSON.stringify(usuario));
  window.dispatchEvent(new Event(SESION_EVENTO));
}

export function actualizarUsuarioGuardado(usuario: UsuarioSesion): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("usuario_sesion", JSON.stringify(usuario));
  window.dispatchEvent(new Event(SESION_EVENTO));
}

export function limpiarSesion(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  localStorage.removeItem("usuario_sesion");
  window.dispatchEvent(new Event(SESION_EVENTO));
}

async function renovarTokenSilencioso(): Promise<string | null> {
  const refresh = obtenerTokenRefresh();
  if (!refresh) return null;
  try {
    const res = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });
    if (!res.ok) return null;
    const data = (await res.json()) as { access?: string; refresh?: string };
    if (!data.access) return null;
    localStorage.setItem("access_token", data.access);
    if (data.refresh) {
      localStorage.setItem("refresh_token", data.refresh);
    }
    return data.access;
  } catch {
    return null;
  }
}

export async function apiFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  let res: Response;
  const esFormData = typeof FormData !== "undefined" && options?.body instanceof FormData;
  const headers: Record<string, string> = {};

  if (!esFormData) {
    headers["Content-Type"] = "application/json";
  }

  if (options?.headers) {
    Object.assign(headers, options.headers as Record<string, string>);
  }

  try {
    res = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });
  } catch {
    throw new ApiError("No hay conexión con el servidor.", 0);
  }

  if (res.status === 429) {
    throw new ApiError(
      "Demasiadas solicitudes. Espera unos segundos e intenta de nuevo.",
      429
    );
  }

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    if (res.status === 401 || errorData?.code === "token_not_valid") {
      throw new ApiError(MENSAJE_SESION_EXPIRADA, 401);
    }
    const mensaje =
      errorData.detail ||
      (typeof errorData === "object" && errorData !== null
        ? Object.values(errorData).flat().join(" ")
        : "") ||
      "Error al procesar la solicitud.";
    throw new ApiError(mensaje, res.status);
  }

  return res.json();
}

export async function apiAuthFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const ejecutarConToken = (token: string | null) => {
    const authHeaders: Record<string, string> = token
      ? { Authorization: `Bearer ${token}` }
      : {};
    return apiFetch<T>(endpoint, {
      ...options,
      headers: {
        ...authHeaders,
        ...(options?.headers as Record<string, string> | undefined),
      },
    });
  };

  try {
    return await ejecutarConToken(obtenerTokenAcceso());
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      const nuevoToken = await renovarTokenSilencioso();
      if (nuevoToken) {
        return await ejecutarConToken(nuevoToken);
      }
      limpiarSesion();
      throw new ApiError(MENSAJE_SESION_EXPIRADA, 401);
    }
    throw err;
  }
}
