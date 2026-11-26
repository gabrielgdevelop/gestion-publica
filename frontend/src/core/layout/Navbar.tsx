"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import {
  FileText,
  ShieldCheck,
  LogOut,
  LogIn,
  Building2,
  UserCheck,
} from "lucide-react";
import {
  SESION_EVENTO,
  limpiarSesion,
  obtenerUsuarioGuardado,
} from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

function NavbarContenido() {
  const pathname = usePathname();
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioGuardado());
    sincronizar();
    window.addEventListener(SESION_EVENTO, sincronizar);
    window.addEventListener("storage", sincronizar);
    return () => {
      window.removeEventListener(SESION_EVENTO, sincronizar);
      window.removeEventListener("storage", sincronizar);
    };
  }, []);

  const asignacionPrincipal = usuario?.asignaciones?.[0];

  const navLinkClass = (activo: boolean) =>
    `inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
      activo
        ? "bg-[#0F294A] text-white"
        : "text-slate-600 hover:bg-slate-100 hover:text-[#0F294A]"
    }`;

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0F294A]/5 p-1">
              <Image
                src="/imgs/logo-mincyt.png"
                alt="Logo MINCYT"
                width={32}
                height={32}
                className="object-contain"
                priority
              />
            </div>
            <div className="leading-tight">
              <span className="block text-sm font-bold tracking-tight text-[#0F294A]">
                Trámites<span className="text-[#2563EB]">VE</span>
              </span>
              <span className="block text-[11px] font-medium text-slate-500">
                Guía Única Ciudadana · MINCYT
              </span>
            </div>
          </Link>

          <nav className="flex items-center gap-1.5 sm:gap-2">
            <span className="hidden items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 md:inline-flex">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Interoperabilidad activa
            </span>

            <Link href="/" className={navLinkClass(pathname === "/")}>
              Catálogo
            </Link>

            {usuario && (
              <Link
                href="/mi-panel"
                className={navLinkClass(pathname.startsWith("/mi-panel"))}
              >
                <FileText className="h-3.5 w-3.5" />
                Mi Panel
              </Link>
            )}

            {usuario?.es_funcionario && (
              <Link
                href="/backoffice"
                className={navLinkClass(pathname.startsWith("/backoffice"))}
              >
                <ShieldCheck className="h-3.5 w-3.5" />
                Backoffice
                {asignacionPrincipal && (
                  <span className="hidden rounded bg-blue-500/20 px-1.5 py-0.5 text-[10px] font-mono sm:inline">
                    {asignacionPrincipal.institucion.siglas}
                  </span>
                )}
              </Link>
            )}

            {usuario ? (
              <div className="ml-1 flex items-center gap-2 border-l border-slate-200 pl-2 sm:pl-3">
                <div className="hidden text-right leading-tight lg:block">
                  <span className="block max-w-[150px] truncate text-xs font-semibold text-[#0F294A]">
                    {usuario.nombre_mostrar}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] font-medium text-slate-500">
                    {usuario.tipo_persona === "ORGANIZACION" ? (
                      <Building2 className="h-3 w-3" />
                    ) : (
                      <UserCheck className="h-3 w-3" />
                    )}
                    {usuario.tipo_documento.codigo}-{usuario.numero_documento}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => limpiarSesion()}
                  title="Cerrar sesión"
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Salir</span>
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setMostrarAuth(true)}
                className="ml-1 inline-flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-blue-700"
              >
                <LogIn className="h-3.5 w-3.5" />
                Ingresar
              </button>
            )}
          </nav>
        </div>
      </header>

      <AuthGateModal
        abierto={mostrarAuth}
        onCerrar={() => setMostrarAuth(false)}
        onAutenticado={(u) => {
          setUsuario(u);
          setMostrarAuth(false);
        }}
      />
    </>
  );
}

export function Navbar() {
  return (
    <Suspense
      fallback={
        <header className="sticky top-0 z-40 h-16 border-b border-slate-200/80 bg-white/90 backdrop-blur-md" />
      }
    >
      <NavbarContenido />
    </Suspense>
  );
}
