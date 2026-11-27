"use client";

import { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  Archive,
  ArrowLeft,
  Building2,
  FileText,
  LogOut,
  Menu,
  Plus,
  Shield,
  ShieldCheck,
  User,
  UserCheck,
  X,
} from "lucide-react";
import { cerrarSesionServidor } from "@/core/api/apiClient";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

export type SeccionCuenta = "tramites" | "boveda" | "perfil" | "seguridad";

export const TEMA_SECCION: Record<
  SeccionCuenta,
  {
    fondoCanvas: string;
    pildoraActiva: string;
    iconoFondo: string;
    iconoActivoFondo: string;
    badgeActivo: string;
  }
> = {
  tramites: {
    fondoCanvas: "bg-[#F0F5FF]",
    pildoraActiva: "bg-[#D3E3FD] text-[#0F294A]",
    iconoFondo: "bg-blue-100 text-[#2563EB]",
    iconoActivoFondo: "bg-[#2563EB] text-white",
    badgeActivo: "bg-[#2563EB] text-white",
  },
  boveda: {
    fondoCanvas: "bg-[#F0FDFA]",
    pildoraActiva: "bg-[#CCFBF1] text-[#134E4A]",
    iconoFondo: "bg-teal-100 text-teal-700",
    iconoActivoFondo: "bg-teal-600 text-white",
    badgeActivo: "bg-teal-600 text-white",
  },
  perfil: {
    fondoCanvas: "bg-[#F1FAF5]",
    pildoraActiva: "bg-[#D1F5E0] text-[#064E3B]",
    iconoFondo: "bg-emerald-100 text-emerald-700",
    iconoActivoFondo: "bg-emerald-600 text-white",
    badgeActivo: "bg-emerald-600 text-white",
  },
  seguridad: {
    fondoCanvas: "bg-[#F2F3FE]",
    pildoraActiva: "bg-[#DCE0FF] text-[#1E1B4B]",
    iconoFondo: "bg-indigo-100 text-indigo-600",
    iconoActivoFondo: "bg-indigo-600 text-white",
    badgeActivo: "bg-indigo-600 text-white",
  },
};

interface CuentaSidebarProps {
  usuario: UsuarioSesion;
  seccionActiva: SeccionCuenta;
  totalExpedientes: number;
  totalAlertasVencimiento?: number;
  onCambiarSeccion: (seccion: SeccionCuenta) => void;
}

function obtenerIniciales(nombre: string): string {
  const partes = nombre.trim().split(/\s+/).filter(Boolean);
  if (partes.length === 0) return "TV";
  if (partes.length === 1) return partes[0].slice(0, 2).toUpperCase();
  return `${partes[0][0]}${partes[1][0]}`.toUpperCase();
}

export function CuentaSidebar({
  usuario,
  seccionActiva,
  totalExpedientes,
  totalAlertasVencimiento = 0,
  onCambiarSeccion,
}: CuentaSidebarProps) {
  const [menuMovilAbierto, setMenuMovilAbierto] = useState(false);

  const items: {
    id: SeccionCuenta;
    etiqueta: string;
    icono: typeof FileText;
    badge?: number;
    badgeAlerta?: boolean;
  }[] = [
    { id: "tramites", etiqueta: "Mis trámites", icono: FileText, badge: totalExpedientes },
    {
      id: "boveda",
      etiqueta: "Mi Bóveda Digital",
      icono: Archive,
      badge: totalAlertasVencimiento > 0 ? totalAlertasVencimiento : undefined,
      badgeAlerta: totalAlertasVencimiento > 0,
    },
    { id: "perfil", etiqueta: "Información personal", icono: User },
    { id: "seguridad", etiqueta: "Seguridad", icono: Shield },
  ];

  const seccionActualEtiqueta =
    items.find((i) => i.id === seccionActiva)?.etiqueta || "Mi Cuenta";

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
            {seccionActualEtiqueta}
          </span>
          <button
            type="button"
            onClick={() => setMenuMovilAbierto((v) => !v)}
            aria-expanded={menuMovilAbierto}
            aria-label={menuMovilAbierto ? "Cerrar menú" : "Abrir menú de cuenta"}
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-[#0F294A] shadow-2xs transition hover:bg-slate-50"
          >
            {menuMovilAbierto ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {menuMovilAbierto && (
          <div className="animate-step-enter border-t border-slate-100 bg-white px-4 pb-5 pt-3 shadow-lg">
            <div className="mb-3 flex items-center gap-3 rounded-2xl bg-slate-50 px-3.5 py-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#2563EB]/10 text-xs font-bold text-[#2563EB]">
                {obtenerIniciales(usuario.nombre_mostrar)}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-bold text-[#0F294A]">
                  {usuario.nombre_mostrar}
                </p>
                <p className="truncate text-[11px] text-slate-500">{usuario.email}</p>
              </div>
            </div>

            <nav aria-label="Menú de Mi Cuenta" className="space-y-1">
              {items.map((item) => {
                const Icono = item.icono;
                const activa = seccionActiva === item.id;
                const tema = TEMA_SECCION[item.id];
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      onCambiarSeccion(item.id);
                      setMenuMovilAbierto(false);
                    }}
                    className={`flex w-full items-center justify-between gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-semibold transition ${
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
                          item.badgeAlerta
                            ? "bg-amber-500 text-white"
                            : activa
                              ? tema.badgeActivo
                              : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {item.badge}
                      </span>
                    )}
                  </button>
                );
              })}

              {usuario.es_funcionario && (
                <Link
                  href="/backoffice"
                  onClick={() => setMenuMovilAbierto(false)}
                  className="flex w-full items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 hover:text-[#0F294A]"
                >
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-amber-100 text-amber-700">
                    <ShieldCheck className="h-3.5 w-3.5" />
                  </span>
                  Backoffice Institucional
                </Link>
              )}
            </nav>

            <div className="mt-4 space-y-2 border-t border-slate-100 pt-3">
              <Link
                href="/"
                onClick={() => setMenuMovilAbierto(false)}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700"
              >
                <Plus className="h-4 w-4" />
                Iniciar nuevo trámite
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

      {/* Rail izquierdo abierto estilo Google Cuenta (mismo fondo, cero borde pared) */}
      <aside className="hidden lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-72 lg:shrink-0 lg:flex-col lg:justify-between">
        <div className="px-5 py-7">
          <Link href="/" className="flex items-center gap-2.5 px-2">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white p-1.5 shadow-2xs ring-1 ring-slate-200/60">
              <Image
                src="/imgs/logo-mincyt.png"
                alt="Logo MINCYT"
                width={26}
                height={26}
                className="object-contain"
              />
            </div>
            <div className="leading-tight">
              <span className="block text-base font-bold tracking-tight text-[#0F294A]">
                Trámites<span className="text-[#2563EB]">VE</span>{" "}
                <span className="font-normal text-slate-500">Cuenta</span>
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

          <nav aria-label="Menú personal" className="mt-7 space-y-1.5">
            {items.map((item) => {
              const Icono = item.icono;
              const activa = seccionActiva === item.id;
              const tema = TEMA_SECCION[item.id];
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onCambiarSeccion(item.id)}
                  className={`flex w-full items-center justify-between gap-3 rounded-full px-3 py-2.5 text-sm font-semibold transition-all duration-300 ${
                    activa
                      ? tema.pildoraActiva
                      : "text-slate-700 hover:bg-white/70 hover:text-[#0F294A]"
                  }`}
                >
                  <span className="inline-flex items-center gap-3">
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full transition-colors duration-300 ${
                        activa ? tema.iconoActivoFondo : tema.iconoFondo
                      }`}
                    >
                      <Icono className="h-4 w-4" />
                    </span>
                    {item.etiqueta}
                  </span>
                  {typeof item.badge === "number" && item.badge > 0 && (
                    <span
                      className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                        item.badgeAlerta
                          ? "bg-amber-500 text-white"
                          : activa
                            ? tema.badgeActivo
                            : "bg-white/90 text-slate-600"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}

            {usuario.es_funcionario && (
              <Link
                href="/backoffice"
                className="flex w-full items-center gap-3 rounded-full px-3 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-white/70 hover:text-[#0F294A]"
              >
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-amber-100 text-amber-700">
                  <ShieldCheck className="h-4 w-4" />
                </span>
                Backoffice
              </Link>
            )}
          </nav>

          <div className="mt-7 px-1">
            <Link
              href="/"
              className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#2563EB] px-4 py-3 text-xs font-semibold text-white shadow-[0_6px_18px_rgba(37,99,235,0.24)] transition hover:bg-blue-700"
            >
              <Plus className="h-4 w-4" />
              Iniciar nuevo trámite
            </Link>
          </div>
        </div>

        {/* Pie discreto con titular + salir */}
        <div className="px-5 pb-6">
          <div className="flex items-center gap-3 rounded-full bg-white/80 p-2 pr-3 shadow-2xs ring-1 ring-slate-200/60">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#2563EB]/10 text-xs font-bold text-[#2563EB]">
              {obtenerIniciales(usuario.nombre_mostrar)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-bold text-[#0F294A]">
                {usuario.nombre_mostrar}
              </p>
              <p className="inline-flex items-center gap-1 font-mono text-[10px] text-slate-500">
                {usuario.tipo_persona === "ORGANIZACION" ? (
                  <Building2 className="h-2.5 w-2.5 shrink-0" />
                ) : (
                  <UserCheck className="h-2.5 w-2.5 shrink-0" />
                )}
                {usuario.tipo_documento.codigo}-{usuario.numero_documento}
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
