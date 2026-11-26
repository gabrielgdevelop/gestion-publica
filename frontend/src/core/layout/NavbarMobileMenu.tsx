"use client";

import Link from "next/link";
import { Building2, FileText, LogOut, ShieldCheck, UserCheck } from "lucide-react";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

interface NavbarMobileMenuProps {
  pathname: string;
  usuario: UsuarioSesion | null;
  siglasInstitucion?: string;
  onCerrarSesion: () => void;
}

export function NavbarMobileMenu({
  pathname,
  usuario,
  siglasInstitucion,
  onCerrarSesion,
}: NavbarMobileMenuProps) {
  const mobileLinkClass = (activo: boolean) =>
    `flex items-center justify-between rounded-2xl px-4 py-3 text-sm font-semibold transition active:scale-[0.99] ${
      activo ? "bg-[#2563EB]/10 text-[#2563EB]" : "text-[#0F294A] hover:bg-slate-50"
    }`;

  return (
    <div className="animate-step-enter border-t border-slate-100 bg-white px-4 pb-5 pt-3 shadow-lg md:hidden">
      {usuario && (
        <div className="mb-3 flex items-center justify-between gap-3 rounded-2xl bg-[#F8FAFC] px-4 py-3">
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-[#0F294A]">{usuario.nombre_mostrar}</p>
            <p className="mt-0.5 inline-flex items-center gap-1 text-xs text-slate-500">
              {usuario.tipo_persona === "ORGANIZACION" ? (
                <Building2 className="h-3.5 w-3.5" />
              ) : (
                <UserCheck className="h-3.5 w-3.5" />
              )}
              {usuario.tipo_documento.codigo}-{usuario.numero_documento}
            </p>
          </div>
          {siglasInstitucion && (
            <span className="shrink-0 rounded-full bg-[#2563EB]/10 px-2.5 py-1 font-mono text-[11px] font-bold text-[#2563EB]">
              {siglasInstitucion}
            </span>
          )}
        </div>
      )}

      <nav className="space-y-1">
        <Link href="/" className={mobileLinkClass(pathname === "/")}>
          Catálogo de trámites
        </Link>
        <Link
          href="/como-funciona"
          className={mobileLinkClass(pathname.startsWith("/como-funciona"))}
        >
          Cómo funciona
        </Link>
        {usuario && (
          <Link href="/mi-panel" className={mobileLinkClass(pathname.startsWith("/mi-panel"))}>
            <span className="inline-flex items-center gap-2">
              <FileText className="h-4 w-4" />
              Mi Panel y Expedientes
            </span>
          </Link>
        )}
        {usuario?.es_funcionario && (
          <Link
            href="/backoffice"
            className={mobileLinkClass(pathname.startsWith("/backoffice"))}
          >
            <span className="inline-flex items-center gap-2">
              <ShieldCheck className="h-4 w-4" />
              Backoffice Institucional
            </span>
          </Link>
        )}
      </nav>

      {usuario && (
        <button
          type="button"
          onClick={onCerrarSesion}
          className="mt-3 flex w-full items-center justify-center gap-2 rounded-2xl border border-slate-200 py-3 text-xs font-semibold text-slate-600 transition active:scale-[0.99] hover:border-red-200 hover:bg-red-50 hover:text-red-600"
        >
          <LogOut className="h-4 w-4" />
          Cerrar sesión
        </button>
      )}
    </div>
  );
}
