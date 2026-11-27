import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

const API_BASE_URL =
  typeof window === "undefined"
    ? process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://nginx-lb/api/v1"
    : process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1";

export const SESION_EVENTO = "tramitesve:sesion-cambiada";

const MENSAJE_SESION_EXPIRADA =
  "Tu sesión venció. Inicia sesión nuevamente para continuar.";

let usuarioEnMemoria: UsuarioSesion | null = null;
let sesionVerificada = false;
let promesaHidratacion: Promise<UsuarioSesion | null> | null = null;

export class ApiError extends Error {
  status: number;
  data?: Record<string, unknown>;
  constructor(message: string, status: number, data?: Record<string, unknown>) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

function notificarCambioSesion(): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(SESION_EVENTO));
  }
}

export function obtenerUsuarioActual(): UsuarioSesion | null {
  return usuarioEnMemoria;
}

export function establecerUsuarioSesion(usuario: UsuarioSesion | null): void {
  usuarioEnMemoria = usuario;
  sesionVerificada = true;
  notificarCambioSesion();
}

async function renovarCookieSilencioso(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
    });
    return res.ok;
  } catch {
    return false;
  }
}

export async function hidratarSesion(forzar = false): Promise<UsuarioSesion | null> {
  if (typeof window === "undefined") return null;
  if (sesionVerificada && !forzar) return usuarioEnMemoria;
  if (promesaHidratacion && !forzar) return promesaHidratacion;

  promesaHidratacion = (async () => {
    try {
      let res = await fetch(`${API_BASE_URL}/auth/me/`, {
        method: "GET",
        credentials: "include",
      });
      if (res.status === 401) {
        const renovado = await renovarCookieSilencioso();
        if (renovado) {
          res = await fetch(`${API_BASE_URL}/auth/me/`, {
            method: "GET",
            credentials: "include",
          });
        }
      }
      if (res.ok) {
        const data = (await res.json()) as { usuario: UsuarioSesion };
        usuarioEnMemoria = data.usuario;
      } else {
        usuarioEnMemoria = null;
      }
    } catch {
      usuarioEnMemoria = null;
    } finally {
      sesionVerificada = true;
      promesaHidratacion = null;
      notificarCambioSesion();
    }
    return usuarioEnMemoria;
  })();

  return promesaHidratacion;
}

export async function cerrarSesionServidor(): Promise<void> {
  try {
    await fetch(`${API_BASE_URL}/auth/logout/`, {
      method: "POST",
      credentials: "include",
    });
  } catch {
    // Limpia estado en memoria aunque el servidor no responda
  } finally {
    usuarioEnMemoria = null;
    sesionVerificada = true;
    notificarCambioSesion();
  }
}

export async function cambiarContextoSesion(targetScope: string): Promise<UsuarioSesion> {
  const data = await apiAuthFetch<{ usuario: UsuarioSesion; active_scope: string }>(
    "/auth/switch-context/",
    {
      method: "POST",
      body: JSON.stringify({ target_scope: targetScope }),
    }
  );
  establecerUsuarioSesion(data.usuario);
  return data.usuario;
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
      credentials: "include",
      headers,
    });
  } catch {
    throw new ApiError(
      "No pudimos conectarnos con TrámitesVE en este momento. Verifica tu conexión a internet o intenta de nuevo en unos segundos.",
      0
    );
  }

  if (res.status === 413) {
    throw new ApiError(
      "El archivo seleccionado supera el tamaño máximo permitido (10 MB). Reduce su peso e intenta subirlo nuevamente.",
      413
    );
  }

  if (res.status === 429) {
    throw new ApiError(
      "Realizaste varios intentos seguidos. Por seguridad, espera unos segundos antes de intentar de nuevo.",
      429
    );
  }

  if (!res.ok) {
    const errorData = (await res.json().catch(() => ({}))) as Record<string, unknown>;
    const esEndpointAuthPublico =
      endpoint.startsWith("/auth/login") ||
      endpoint.startsWith("/auth/registro");
    if (!esEndpointAuthPublico && (res.status === 401 || errorData?.code === "token_not_valid")) {
      throw new ApiError(MENSAJE_SESION_EXPIRADA, 401, errorData);
    }
    if (res.status >= 500) {
      const msgServidor =
        (typeof errorData.mensaje === "string" && errorData.mensaje) ||
        "Ocurrió un inconveniente temporal en la plataforma. No es un error de tus datos; intenta nuevamente en unos momentos.";
      throw new ApiError(msgServidor, res.status, errorData);
    }
    const mensaje =
      (typeof errorData.mensaje === "string" && errorData.mensaje) ||
      (typeof errorData.detail === "string" && errorData.detail) ||
      (typeof errorData === "object" && errorData !== null
        ? Object.values(errorData).flat().filter((v) => typeof v === "string").join(" ")
        : "") ||
      "Revisa los datos ingresados e intenta nuevamente.";
    throw new ApiError(mensaje, res.status, errorData);
  }

  return res.json();
}

export async function apiAuthFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  try {
    return await apiFetch<T>(endpoint, options);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      const renovado = await renovarCookieSilencioso();
      if (renovado) {
        return await apiFetch<T>(endpoint, options);
      }
      establecerUsuarioSesion(null);
      throw new ApiError(MENSAJE_SESION_EXPIRADA, 401);
    }
    throw err;
  }
}
