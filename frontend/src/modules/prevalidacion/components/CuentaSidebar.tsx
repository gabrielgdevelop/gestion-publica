"use client";

import Image from "next/image";
import Link from "next/link";
import {
  ArrowLeft,
  Building2,
  FileText,
  LogOut,
  Plus,
  Shield,
  ShieldCheck,
  User,
  UserCheck,
} from "lucide-react";
import { cerrarSesionServidor } from "@/core/api/apiClient";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

export type SeccionCuenta = "tramites" | "perfil" | "seguridad";

interface CuentaSidebarProps {
  usuario: UsuarioSesion;
  seccionActiva: SeccionCuenta;
  totalExpedientes: number;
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
  onCambiarSeccion,
}: CuentaSidebarProps) {
  const items: {
    id: SeccionCuenta;
    etiqueta: string;
    icono: typeof FileText;
    badge?: number;
  }[] = [
    { id: "tramites", etiqueta: "Mis trámites", icono: FileText, badge: totalExpedientes },
    { id: "perfil", etiqueta: "Información personal", icono: User },
    { id: "seguridad", etiqueta: "Seguridad", icono: Shield },
  ];

  return (
    <>
      {/* Cabecera móvil dedicada al panel personal (< lg) */}
      <div className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 pt-[env(safe-area-inset-top)] backdrop-blur-md lg:hidden">
        <div className="flex items-center justify-between gap-3 px-4 py-3">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Portal
          </Link>
          <span className="text-sm font-bold text-[#0F294A]">Mi Cuenta</span>
          <button
            type="button"
            onClick={() => void cerrarSesionServidor()}
            aria-label="Cerrar sesión"
            className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-slate-200 text-slate-500 hover:text-red-600"
          >
            <LogOut className="h-3.5 w-3.5" />
          </button>
        </div>
        <nav
          aria-label="Secciones de mi cuenta"
          className="flex gap-1.5 overflow-x-auto px-4 pb-3"
        >
          {items.map((item) => {
            const Icono = item.icono;
            const activa = seccionActiva === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onCambiarSeccion(item.id)}
                className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-3.5 py-2 text-xs font-semibold transition ${
                  activa
                    ? "bg-[#2563EB] text-white shadow-xs"
                    : "bg-slate-100/80 text-slate-600 hover:text-[#0F294A]"
                }`}
              >
                <Icono className="h-3.5 w-3.5" />
                {item.etiqueta}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Sidebar completo anclado a la izquierda en escritorio (lg+) */}
      <aside className="hidden lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-72 lg:shrink-0 lg:flex-col lg:justify-between lg:border-r lg:border-slate-200/80 lg:bg-white">
        <div className="p-6">
          <div className="flex items-center justify-between gap-2">
            <Link href="/" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-50 p-1 ring-1 ring-slate-200/70">
                <Image
                  src="/imgs/logo-mincyt.png"
                  alt="Logo MINCYT"
                  width={28}
                  height={28}
                  className="object-contain"
                />
              </div>
              <div className="leading-tight">
                <span className="block text-sm font-bold tracking-tight text-[#0F294A]">
                  Trámites<span className="text-[#2563EB]">VE</span>
                </span>
                <span className="block text-[11px] font-medium text-slate-400">
                  Mi Espacio Personal
                </span>
              </div>
            </Link>
          </div>

          <Link
            href="/"
            className="mt-5 inline-flex w-full items-center gap-2 rounded-2xl border border-slate-200/80 bg-[#F8FAFC] px-3.5 py-2.5 text-xs font-semibold text-slate-600 transition hover:border-[#2563EB]/30 hover:bg-blue-50/40 hover:text-[#2563EB]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver al portal principal
          </Link>

          <p className="mt-7 px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Mi cuenta
          </p>

          <nav aria-label="Menú personal" className="mt-2 space-y-1">
            {items.map((item) => {
              const Icono = item.icono;
              const activa = seccionActiva === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onCambiarSeccion(item.id)}
                  className={`flex w-full items-center justify-between gap-3 rounded-2xl px-4 py-3 text-sm font-semibold transition ${
                    activa
                      ? "bg-[#2563EB]/10 text-[#2563EB]"
                      : "text-slate-600 hover:bg-slate-50 hover:text-[#0F294A]"
                  }`}
                >
                  <span className="inline-flex items-center gap-3">
                    <Icono className="h-4 w-4 shrink-0" />
                    {item.etiqueta}
                  </span>
                  {typeof item.badge === "number" && item.badge > 0 && (
                    <span
                      className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                        activa ? "bg-[#2563EB] text-white" : "bg-slate-100 text-slate-600"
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
                className="flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-[#0F294A]"
              >
                <ShieldCheck className="h-4 w-4 shrink-0 text-[#2563EB]" />
                Backoffice Institucional
              </Link>
            )}
          </nav>

          <div className="mt-6">
            <Link
              href="/"
              className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#2563EB] px-4 py-3 text-xs font-semibold text-white shadow-[0_6px_18px_rgba(37,99,235,0.26)] transition hover:bg-blue-700"
            >
              <Plus className="h-4 w-4" />
              Iniciar nuevo trámite
            </Link>
          </div>
        </div>

        {/* Pie del sidebar con titular + salir */}
        <div className="border-t border-slate-100 p-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#2563EB]/10 text-xs font-bold text-[#2563EB]">
              {obtenerIniciales(usuario.nombre_mostrar)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-bold text-[#0F294A]">
                {usuario.nombre_mostrar}
              </p>
              <p className="mt-0.5 inline-flex items-center gap-1 font-mono text-[11px] text-slate-500">
                {usuario.tipo_persona === "ORGANIZACION" ? (
                  <Building2 className="h-3 w-3 shrink-0" />
                ) : (
                  <UserCheck className="h-3 w-3 shrink-0" />
                )}
                {usuario.tipo_documento.codigo}-{usuario.numero_documento}
              </p>
            </div>
            <button
              type="button"
              onClick={() => void cerrarSesionServidor()}
              title="Cerrar sesión"
              aria-label="Cerrar sesión"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-500 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
