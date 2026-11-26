"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import {
  Building2,
  FileText,
  LogIn,
  LogOut,
  Menu,
  ShieldCheck,
  UserCheck,
  X,
} from "lucide-react";
import {
  SESION_EVENTO,
  limpiarSesion,
  obtenerUsuarioGuardado,
} from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import { NavbarMobileMenu } from "./NavbarMobileMenu";

function NavbarContenido() {
  const pathname = usePathname();
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);
  const [menuMovilAbierto, setMenuMovilAbierto] = useState(false);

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

  useEffect(() => {
    setMenuMovilAbierto(false);
  }, [pathname]);

  const asignacionPrincipal = usuario?.asignaciones?.[0];

  const navLinkClass = (activo: boolean) =>
    `inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
      activo
        ? "bg-[#2563EB]/10 text-[#2563EB]"
        : "text-slate-600 hover:bg-slate-100/80 hover:text-[#0F294A]"
    }`;

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-slate-100 bg-white/90 pt-[env(safe-area-inset-top)] backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <Link href="/" className="flex min-w-0 shrink-0 items-center gap-2.5 sm:gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-50 p-1 ring-1 ring-slate-200/70">
              <Image
                src="/imgs/logo-mincyt.png"
                alt="Logo MINCYT"
                width={32}
                height={32}
                className="object-contain"
                priority
              />
            </div>
            <div className="min-w-0 leading-tight">
              <span className="block whitespace-nowrap text-sm font-bold tracking-tight text-[#0F294A]">
                Trámites<span className="text-[#2563EB]">VE</span>
              </span>
              <span className="hidden whitespace-nowrap text-[11px] font-medium text-slate-400 min-[360px]:block">
                Portal Ciudadano · MINCYT
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-1.5 md:flex">
            <Link href="/" className={navLinkClass(pathname === "/")}>
              Catálogo
            </Link>
            <Link
              href="/como-funciona"
              className={navLinkClass(pathname.startsWith("/como-funciona"))}
            >
              Cómo funciona
            </Link>
            {usuario && (
              <Link href="/mi-panel" className={navLinkClass(pathname.startsWith("/mi-panel"))}>
                <FileText className="h-3.5 w-3.5 shrink-0" />
                Mi Panel
              </Link>
            )}
            {usuario?.es_funcionario && (
              <Link
                href="/backoffice"
                className={navLinkClass(pathname.startsWith("/backoffice"))}
              >
                <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                Backoffice
                {asignacionPrincipal && (
                  <span className="rounded-full bg-[#2563EB]/15 px-1.5 py-0.5 font-mono text-[10px] text-[#2563EB]">
                    {asignacionPrincipal.institucion.siglas}
                  </span>
                )}
              </Link>
            )}

            {usuario ? (
              <div className="ml-1.5 flex items-center gap-2.5 border-l border-slate-100 pl-3">
                <div className="hidden text-right leading-tight lg:block">
                  <span className="block max-w-[150px] truncate text-xs font-semibold text-[#0F294A]">
                    {usuario.nombre_mostrar}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] font-medium text-slate-400">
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
                  className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Salir
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setMostrarAuth(true)}
                className="ml-1.5 inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full bg-[#2563EB] px-4 py-1.5 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.28)] transition hover:bg-blue-700"
              >
                <LogIn className="h-3.5 w-3.5" />
                Ingresar
              </button>
            )}
          </nav>

          <div className="flex shrink-0 items-center gap-2 md:hidden">
            {!usuario && (
              <button
                type="button"
                onClick={() => setMostrarAuth(true)}
                className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white shadow-[0_4px_12px_rgba(37,99,235,0.26)] active:scale-95"
              >
                <LogIn className="h-3.5 w-3.5" />
                Ingresar
              </button>
            )}
            <button
              type="button"
              onClick={() => setMenuMovilAbierto((v) => !v)}
              aria-expanded={menuMovilAbierto}
              aria-label={menuMovilAbierto ? "Cerrar menú" : "Abrir menú"}
              className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-slate-200/80 bg-white text-[#0F294A] transition active:scale-95"
            >
              {menuMovilAbierto ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {menuMovilAbierto && (
          <NavbarMobileMenu
            pathname={pathname}
            usuario={usuario}
            siglasInstitucion={asignacionPrincipal?.institucion.siglas}
            onCerrarSesion={() => {
              limpiarSesion();
              setMenuMovilAbierto(false);
            }}
          />
        )}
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
        <header className="sticky top-0 z-40 h-16 border-b border-slate-100 bg-white/90 backdrop-blur-md" />
      }
    >
      <NavbarContenido />
    </Suspense>
  );
}
