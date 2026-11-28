"use client";

import { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  ArrowLeft,
  Building2,
  Eye,
  FileText,
  Inbox,
  Landmark,
  Layers,
  LogOut,
  Menu,
  Server,
  X,
} from "lucide-react";
import { cerrarSesionServidor } from "@/core/api/apiClient";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

export type SeccionBackoffice =
  | "expedientes"
  | "outbox"
  | "versionado"
  | "auditoria"
  | "master";

export const TEMA_BACKOFFICE: Record<
  SeccionBackoffice,
  {
    fondoCanvas: string;
    pildoraActiva: string;
    iconoFondo: string;
    iconoActivoFondo: string;
    badgeActivo: string;
  }
> = {
  expedientes: {
    fondoCanvas: "bg-[#F0F5FF]",
    pildoraActiva: "bg-[#D3E3FD] text-[#0F294A]",
    iconoFondo: "bg-blue-100 text-[#2563EB]",
    iconoActivoFondo: "bg-[#2563EB] text-white",
    badgeActivo: "bg-[#2563EB] text-white",
  },
  outbox: {
    fondoCanvas: "bg-[#F0FDFA]",
    pildoraActiva: "bg-[#CCFBF1] text-[#134E4A]",
    iconoFondo: "bg-teal-100 text-teal-700",
    iconoActivoFondo: "bg-teal-600 text-white",
    badgeActivo: "bg-teal-600 text-white",
  },
  versionado: {
    fondoCanvas: "bg-[#F2F3FE]",
    pildoraActiva: "bg-[#DCE0FF] text-[#1E1B4B]",
    iconoFondo: "bg-indigo-100 text-indigo-600",
    iconoActivoFondo: "bg-indigo-600 text-white",
    badgeActivo: "bg-indigo-600 text-white",
  },
  auditoria: {
    fondoCanvas: "bg-[#FFFBEB]",
    pildoraActiva: "bg-[#FDE68A] text-[#78350F]",
    iconoFondo: "bg-amber-100 text-amber-700",
    iconoActivoFondo: "bg-amber-600 text-white",
    badgeActivo: "bg-amber-600 text-white",
  },
  master: {
    fondoCanvas: "bg-[#F1FAF5]",
    pildoraActiva: "bg-[#D1F5E0] text-[#064E3B]",
    iconoFondo: "bg-emerald-100 text-emerald-700",
    iconoActivoFondo: "bg-emerald-600 text-white",
    badgeActivo: "bg-emerald-600 text-white",
  },
};

interface BackofficeSidebarProps {
  usuario: UsuarioSesion;
  seccionActiva: SeccionBackoffice;
  totalPendientes: number;
  puedeVersionar: boolean;
  esInspector: boolean;
  esMaster: boolean;
  onCambiarSeccion: (seccion: SeccionBackoffice) => void;
}

function obtenerIniciales(nombre: string): string {
  const partes = nombre.trim().split(/\s+/).filter(Boolean);
  if (partes.length === 0) return "FN";
  if (partes.length === 1) return partes[0].slice(0, 2).toUpperCase();
  return `${partes[0][0]}${partes[1][0]}`.toUpperCase();
}

export function BackofficeSidebar({
  usuario,
  seccionActiva,
  totalPendientes,
  puedeVersionar,
  esInspector,
  esMaster,
  onCambiarSeccion,
}: BackofficeSidebarProps) {
  const [menuMovilAbierto, setMenuMovilAbierto] = useState(false);
  const asignacionPrincipal = usuario.asignaciones?.[0];

  const items: {
    id: SeccionBackoffice;
    etiqueta: string;
    icono: typeof Inbox;
    badge?: number;
  }[] = [
    { id: "expedientes", etiqueta: "Solicitudes", icono: Inbox, badge: totalPendientes },
    { id: "outbox", etiqueta: "Sincronización", icono: Server },
  ];

  if (puedeVersionar) {
    items.push({ id: "versionado", etiqueta: "Versionar trámites", icono: Layers });
  }
  if (esInspector) {
    items.push({ id: "auditoria", etiqueta: "Auditoría e Inspectoría", icono: Eye });
  }
  if (esMaster) {
    items.push({ id: "master", etiqueta: "Instituciones y Requisitos", icono: Landmark });
  }

  return (
    <>
      {/* Cabecera móvil con botón hamburguesa de 3 líneas (< lg) */}
      <div className="sticky top-0 z-30 border-b border-slate-200/70 bg-white/90 pt-[env(safe-area-inset-top)] backdrop-blur-md lg:hidden">
        <div className="flex items-center justify-between gap-3 px-4 py-3">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 text-xs font-semibold text-[#0F294A] shadow-2xs ring-1 ring-slate-200/80 transition hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Portal
          </Link>
          <span className="truncate text-sm font-bold text-[#0F294A]">
            Backoffice {asignacionPrincipal?.institucion.siglas || ""}
          </span>
          <button
            type="button"
            onClick={() => setMenuMovilAbierto((v) => !v)}
            aria-expanded={menuMovilAbierto}
            aria-label={menuMovilAbierto ? "Cerrar menú" : "Abrir menú institucional"}
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-[#0F294A] shadow-2xs transition hover:bg-slate-50"
          >
            {menuMovilAbierto ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {menuMovilAbierto && (
          <div className="animate-step-enter border-t border-slate-100 bg-white px-4 pb-5 pt-3 shadow-lg">
            <div className="mb-3 flex items-center gap-3 rounded-2xl bg-slate-50 px-3.5 py-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#0F294A] text-xs font-bold text-white">
                {obtenerIniciales(usuario.nombre_mostrar)}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-bold text-[#0F294A]">
                  {usuario.nombre_mostrar}
                </p>
                <p className="truncate text-[11px] text-slate-500">
                  {(asignacionPrincipal?.rol.nombre || "Funcionario").replace(/\s*\([^)]*\)/g, "")}
                </p>
              </div>
            </div>

            <nav aria-label="Menú institucional" className="space-y-1">
              {items.map((item) => {
                const Icono = item.icono;
                const activa = seccionActiva === item.id;
                const tema = TEMA_BACKOFFICE[item.id];
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      onCambiarSeccion(item.id);
                      setMenuMovilAbierto(false);
                    }}
                    className={`flex w-full items-center justify-between gap-3 rounded-2xl px-3.5 py-2.5 text-left text-sm font-semibold transition ${
                      activa
                        ? tema.pildoraActiva
                        : "text-slate-700 hover:bg-slate-50 hover:text-[#0F294A]"
                    }`}
                  >
                    <span className="inline-flex items-center gap-3">
                      <span
                        className={`flex h-7 w-7 items-center justify-center rounded-full ${
                          activa ? tema.iconoActivoFondo : tema.iconoFondo
                        }`}
                      >
                        <Icono className="h-3.5 w-3.5" />
                      </span>
                      {item.etiqueta}
                    </span>
                    {typeof item.badge === "number" && item.badge > 0 && (
                      <span
                        className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                          activa ? tema.badgeActivo : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {item.badge}
                      </span>
                    )}
                  </button>
                );
              })}
            </nav>

            <div className="mt-4 space-y-2 border-t border-slate-100 pt-3">
              <Link
                href="/mi-panel"
                onClick={() => setMenuMovilAbierto(false)}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-100"
              >
                <FileText className="h-4 w-4" />
                Ir a mi perfil personal
              </Link>
              <button
                type="button"
                onClick={() => {
                  setMenuMovilAbierto(false);
                  void cerrarSesionServidor();
                }}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 px-4 py-2.5 text-xs font-semibold text-slate-600 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
              >
                <LogOut className="h-4 w-4" />
                Cerrar sesión
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Rail izquierdo abierto estilo Google Workspace */}
      <aside className="hidden lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-72 lg:shrink-0 lg:flex-col lg:justify-between">
        <div className="px-5 py-7">
          <Link href="/" className="flex items-center gap-2.5 px-2">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white p-1.5 shadow-2xs ring-1 ring-slate-200/60">
              <Image
                src="/imgs/logo-mincyt.png"
                alt="Logo MINCYT"
                width={30}
                height={30}
                className="object-contain"
              />
            </div>
            <div className="leading-tight">
              <span className="block text-base font-bold tracking-tight text-[#0F294A]">
                Trámites<span className="text-[#2563EB]">VE</span>
              </span>
              <span className="block text-[11px] font-semibold text-slate-500">
                Espacio de Trabajo · {asignacionPrincipal?.institucion.siglas || "Institucional"}
              </span>
            </div>
          </Link>

          <Link
            href="/"
            className="mt-5 inline-flex items-center gap-2 rounded-full bg-white/80 px-3.5 py-2 text-xs font-semibold text-slate-600 shadow-2xs ring-1 ring-slate-200/60 transition hover:bg-white hover:text-[#2563EB]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver al portal
          </Link>

          <nav aria-label="Menú operativo institucional" className="mt-7 space-y-1.5">
            {items.map((item) => {
              const Icono = item.icono;
              const activa = seccionActiva === item.id;
              const tema = TEMA_BACKOFFICE[item.id];
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onCambiarSeccion(item.id)}
                  className={`flex w-full items-center justify-between gap-3 rounded-full px-3 py-2.5 text-left text-sm font-semibold transition-all duration-300 ${
                    activa
                      ? tema.pildoraActiva
                      : "text-slate-700 hover:bg-white/70 hover:text-[#0F294A]"
                  }`}
                >
                  <span className="inline-flex min-w-0 items-center gap-3">
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full transition-colors duration-300 ${
                        activa ? tema.iconoActivoFondo : tema.iconoFondo
                      }`}
                    >
                      <Icono className="h-4 w-4" />
                    </span>
                    <span className="truncate">{item.etiqueta}</span>
                  </span>
                  {typeof item.badge === "number" && item.badge > 0 && (
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                        activa ? tema.badgeActivo : "bg-white/90 text-slate-600"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          <div className="mt-7 border-t border-slate-200/60 pt-4">
            <Link
              href="/mi-panel"
              className="flex w-full items-center gap-3 rounded-full px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-white/70 hover:text-[#0F294A]"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white text-slate-500 ring-1 ring-slate-200/80">
                <FileText className="h-3.5 w-3.5" />
              </span>
              Ir a mi perfil personal
            </Link>
          </div>
        </div>

        {/* Pie del rail: funcionario activo + cerrar sesión */}
        <div className="px-5 pb-6">
          <div className="flex items-center gap-2.5 overflow-hidden rounded-full bg-white/90 p-2 pr-2.5 shadow-2xs ring-1 ring-slate-200/70">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#0F294A] text-xs font-bold text-white">
              {obtenerIniciales(usuario.nombre_mostrar)}
            </div>
            <div className="min-w-0 flex-1 overflow-hidden">
              <p
                className="truncate text-xs font-bold text-[#0F294A]"
                title={usuario.nombre_mostrar}
              >
                {usuario.nombre_mostrar}
              </p>
              <p
                className="flex min-w-0 items-center gap-1 text-[10px] text-slate-500"
                title={asignacionPrincipal?.rol.nombre || "Funcionario"}
              >
                <Building2 className="h-2.5 w-2.5 shrink-0 text-[#2563EB]" />
                <span className="truncate">
                  {(asignacionPrincipal?.rol.nombre || "Funcionario").replace(/\s*\([^)]*\)/g, "")}
                </span>
              </p>
            </div>
            <button
              type="button"
              onClick={() => void cerrarSesionServidor()}
              title="Cerrar sesión"
              aria-label="Cerrar sesión"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-slate-400 transition hover:bg-red-50 hover:text-red-600"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
