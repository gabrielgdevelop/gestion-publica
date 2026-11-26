"use client";

import Link from "next/link";
import { Building2, FileText, Plus, Shield, User, UserCheck } from "lucide-react";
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
    <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
      {/* Ficha resumida del titular */}
      <div className="rounded-3xl border border-slate-200/80 bg-white p-5 shadow-xs">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#2563EB]/10 font-bold text-[#2563EB]">
            {obtenerIniciales(usuario.nombre_mostrar)}
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-[#0F294A]">{usuario.nombre_mostrar}</p>
            <p className="mt-0.5 inline-flex items-center gap-1 font-mono text-[11px] text-slate-500">
              {usuario.tipo_persona === "ORGANIZACION" ? (
                <Building2 className="h-3 w-3 shrink-0" />
              ) : (
                <UserCheck className="h-3 w-3 shrink-0" />
              )}
              {usuario.tipo_documento.codigo}-{usuario.numero_documento}
            </p>
          </div>
        </div>

        {/* Navegación lateral (vertical en desktop, pills horizontales en móvil) */}
        <nav
          aria-label="Secciones de mi cuenta"
          className="mt-5 flex gap-1.5 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible lg:pb-0"
        >
          {items.map((item) => {
            const Icono = item.icono;
            const activa = seccionActiva === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onCambiarSeccion(item.id)}
                className={`flex shrink-0 items-center justify-between gap-2.5 whitespace-nowrap rounded-2xl px-3.5 py-2.5 text-xs font-semibold transition lg:w-full ${
                  activa
                    ? "bg-[#2563EB]/10 text-[#2563EB]"
                    : "text-slate-600 hover:bg-slate-50 hover:text-[#0F294A]"
                }`}
              >
                <span className="inline-flex items-center gap-2.5">
                  <Icono className="h-4 w-4 shrink-0" />
                  {item.etiqueta}
                </span>
                {typeof item.badge === "number" && item.badge > 0 && (
                  <span
                    className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-bold ${
                      activa ? "bg-[#2563EB] text-white" : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="mt-4 hidden border-t border-slate-100 pt-4 lg:block">
          <Link
            href="/"
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-full bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.26)] transition hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            Iniciar nuevo trámite
          </Link>
        </div>
      </div>
    </aside>
  );
}
