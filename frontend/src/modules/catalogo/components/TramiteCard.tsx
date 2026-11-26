"use client";

import Link from "next/link";
import { ArrowRight, Building2, Clock } from "lucide-react";
import type { TramiteResumen } from "../types/catalogo.types";

interface TramiteCardProps {
  tramite: TramiteResumen;
}

export function TramiteCard({ tramite }: TramiteCardProps) {
  return (
    <Link
      href={`/tramites/${tramite.slug}`}
      className="card-focus-hover group flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-6 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] focus-visible:ring-offset-2"
    >
      <div>
        <div className="mb-4 flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-[#0F294A] transition-colors group-hover:bg-[#2563EB]/10 group-hover:text-[#2563EB]">
            <Building2
              aria-hidden="true"
              className="h-3.5 w-3.5 text-slate-400 transition-colors group-hover:text-[#2563EB]"
            />
            {tramite.institucion.siglas}
          </span>
          <span className="text-xs font-medium text-slate-400">{tramite.categoria}</span>
        </div>

        <h3 className="text-lg font-bold tracking-tight text-[#0F294A] transition-colors group-hover:text-[#2563EB]">
          {tramite.titulo}
        </h3>
        <p className="mt-2 text-sm leading-relaxed text-slate-500">
          {tramite.descripcionCorta}
        </p>

        {tramite.tiempo_estimado && (
          <div className="mt-4 flex items-center gap-3 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1">
              <Clock aria-hidden="true" className="h-3.5 w-3.5" />
              {tramite.tiempo_estimado}
            </span>
            <span className="font-mono text-[11px]">{tramite.version}</span>
          </div>
        )}
      </div>

      <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4 text-sm font-semibold text-[#0F294A] transition-colors group-hover:text-[#2563EB]">
        <span>Iniciar o consultar trámite</span>
        <ArrowRight
          aria-hidden="true"
          className="h-4 w-4 text-[#2563EB] transition-transform duration-200 group-hover:translate-x-1.5"
        />
      </div>
    </Link>
  );
}
