"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import {
  ArrowLeftRight,
  Building2,
  Eye,
  FileText,
  Landmark,
  LifeBuoy,
  LogIn,
  LogOut,
  Menu,
  ShieldCheck,
  UserCheck,
  X,
} from "lucide-react";
import {
  SESION_EVENTO,
  cambiarContextoSesion,
  cerrarSesionServidor,
  hidratarSesion,
  obtenerUsuarioActual,
} from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import { NavbarMobileMenu } from "./NavbarMobileMenu";

function NavbarContenido() {
  const pathname = usePathname();
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);
  const [menuMovilAbierto, setMenuMovilAbierto] = useState(false);
  const [cambiandoContexto, setCambiandoContexto] = useState(false);

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioActual());
    sincronizar();
    hidratarSesion().then(setUsuario);
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => {
      window.removeEventListener(SESION_EVENTO, sincronizar);
    };
  }, []);

  useEffect(() => {
    setMenuMovilAbierto(false);
  }, [pathname]);

  const asignacionPrincipal = usuario?.asignaciones?.[0];
  const esInspector = Boolean(
    usuario?.asignaciones?.some((a) => a.rol.solo_lectura_auditoria || a.rol.es_ministro_master)
  );
  const esMaster = Boolean(usuario?.asignaciones?.some((a) => a.rol.es_ministro_master));
  const enModoCiudadano = usuario?.active_scope === "CIUDADANO";

  const handleToggleContexto = async () => {
    if (!usuario || !asignacionPrincipal || cambiandoContexto) return;
    setCambiandoContexto(true);
    try {
      const target = enModoCiudadano ? asignacionPrincipal.institucion.siglas : "CIUDADANO";
      const actualizado = await cambiarContextoSesion(target);
      setUsuario(actualizado);
    } finally {
      setCambiandoContexto(false);
    }
  };

  const navLinkClass = (activo: boolean) =>
    `inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
      activo
        ? "bg-[#0F294A] text-white"
        : "text-slate-600 hover:bg-slate-100 hover:text-[#0F294A]"
    }`;

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white pt-[env(safe-area-inset-top)]">
        {/* Franja oficial soberana estilo USWDS */}
        <div className="border-b border-slate-200/80 bg-[#F1F5F9]">
          <div className="mx-auto flex h-9 max-w-6xl items-center justify-between px-4 text-xs font-medium text-slate-600 sm:px-6 lg:px-8">
            <div className="flex items-center gap-2.5">
              <Image
                src="/imgs/Flag_of_Venezuela.svg"
                alt="Bandera de Venezuela"
                width={26}
                height={18}
                className="h-[18px] w-[26px] shrink-0 rounded-[3px] border border-slate-300/70 object-cover shadow-2xs"
              />
              <span className="truncate font-medium text-slate-700">
                Portal Oficial Unificado · República Bolivariana de Venezuela
              </span>
            </div>
            <span className="hidden font-mono text-[11px] text-slate-500 sm:inline">
              Interoperabilidad Estatal · Cero Duplicidad
            </span>
          </div>
        </div>

        <div className="mx-auto flex h-[72px] max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <Link href="/" className="flex min-w-0 shrink-0 items-center gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-50 p-1.5 ring-1 ring-slate-200/90">
              <Image
                src="/imgs/logo-mincyt.png"
                alt="Logo MINCYT"
                width={40}
                height={40}
                className="h-9 w-9 object-contain"
                priority
              />
            </div>
            <div className="min-w-0 leading-tight">
              <span className="block whitespace-nowrap text-base font-bold tracking-tight text-[#0F294A]">
                Trámites<span className="text-[#1D4ED8]">VE</span>
              </span>
              <span className="hidden whitespace-nowrap text-xs font-medium text-slate-500 min-[360px]:block">
                Ventanilla Única Ciudadana
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            <Link href="/" className={navLinkClass(pathname === "/")}>
              Catálogo
            </Link>
            <Link
              href="/recuperar"
              className={navLinkClass(pathname.startsWith("/recuperar"))}
            >
              <LifeBuoy className="h-3.5 w-3.5 shrink-0" />
              Recuperar
            </Link>
            {usuario && (
              <Link href="/mi-panel" className={navLinkClass(pathname.startsWith("/mi-panel"))}>
                <FileText className="h-3.5 w-3.5 shrink-0" />
                Mi Panel
              </Link>
            )}
            {usuario?.es_funcionario && !enModoCiudadano && (
              <Link
                href="/backoffice"
                className={navLinkClass(pathname.startsWith("/backoffice"))}
              >
                <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                Backoffice
                {asignacionPrincipal && (
                  <span className="rounded bg-white/20 px-1.5 py-0.5 font-mono text-[10px]">
                    {asignacionPrincipal.institucion.siglas}
                  </span>
                )}
              </Link>
            )}
            {esInspector && !enModoCiudadano && (
              <Link
                href="/investigaciones"
                className={navLinkClass(pathname.startsWith("/investigaciones"))}
              >
                <Eye className="h-3.5 w-3.5 shrink-0" />
                Auditoría
              </Link>
            )}
            {esMaster && !enModoCiudadano && (
              <Link
                href="/master"
                className={navLinkClass(pathname.startsWith("/master"))}
              >
                <Landmark className="h-3.5 w-3.5 shrink-0" />
                Master
              </Link>
            )}

            {usuario ? (
              <div className="ml-1.5 flex items-center gap-2 border-l border-slate-200 pl-3">
                {usuario.es_funcionario && asignacionPrincipal && (
                  <button
                    type="button"
                    disabled={cambiandoContexto}
                    onClick={() => void handleToggleContexto()}
                    title="Alternar entre contexto Ciudadano y contexto Funcionario"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-semibold text-[#0F294A] transition hover:bg-slate-100"
                  >
                    <ArrowLeftRight className="h-3 w-3 text-[#1D4ED8]" />
                    {enModoCiudadano ? "Modo Ciudadano" : `Modo ${asignacionPrincipal.institucion.siglas}`}
                  </button>
                )}
                <div className="hidden text-right leading-tight lg:block">
                  <span className="block max-w-[140px] truncate text-xs font-semibold text-[#0F294A]">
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
                  onClick={() => void cerrarSesionServidor()}
                  title="Cerrar sesión"
                  className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 transition hover:border-red-200 hover:bg-red-50 hover:text-red-700"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Salir
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setMostrarAuth(true)}
                className="ml-1.5 inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg bg-[#0F294A] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#163A66]"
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
                className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg bg-[#0F294A] px-3.5 py-2 text-xs font-semibold text-white active:scale-95"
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
              className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-[#0F294A]"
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
              void cerrarSesionServidor();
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
        <header className="sticky top-0 z-40 h-24 border-b border-slate-200 bg-white" />
      }
    >
      <NavbarContenido />
    </Suspense>
  );
}
