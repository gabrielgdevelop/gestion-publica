"use client";

import { Building2, Clock, Wallet } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { TramiteDetalle } from "@/modules/motor-reglas/types/reglas.types";
import type { SolicitudTramite } from "../types/expediente.types";

const PASOS_META = [
  { num: 1, titulo: "Tu caso y requisitos" },
  { num: 2, titulo: "Validación con el ente" },
  { num: 3, titulo: "Documentos y QR" },
];

interface AsistenteCabeceraProps {
  tramite: TramiteDetalle;
  solicitud: SolicitudTramite | null;
  paso: 1 | 2 | 3;
}

export function AsistenteCabecera({ tramite, solicitud, paso }: AsistenteCabeceraProps) {
  return (
    <>
      <section className="mt-4 rounded-3xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1 text-xs font-bold text-[#0F294A]">
              <Building2 className="h-3.5 w-3.5 text-[#2563EB]" />
              {tramite.institucion.siglas}
            </span>
            {tramite.institucion.tipo_entidad && (
              <span className="rounded-lg bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700">
                {tramite.institucion.tipo_entidad.nombre}
              </span>
            )}
            <span className="font-mono text-xs text-slate-400">{tramite.version}</span>
          </div>

          {solicitud && (
            <EstadoBadge
              codigo={solicitud.estado_actual.codigo}
              nombre={solicitud.estado_actual.nombre}
              colorUi={solicitud.estado_actual.color_ui}
            />
          )}
        </div>

        <h1 className="mt-4 text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl">
          {tramite.titulo}
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">
          {tramite.descripcion_corta}
        </p>

        <div className="mt-6 grid grid-cols-2 gap-3 border-t border-slate-100 pt-5 sm:grid-cols-4">
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Tiempo estimado</span>
            <span className="mt-0.5 flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
              <Clock className="h-3.5 w-3.5 text-[#2563EB]" />
              {tramite.tiempo_estimado}
            </span>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Costo base</span>
            <span className="mt-0.5 flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
              <Wallet className="h-3.5 w-3.5 text-emerald-600" />
              {tramite.costo_base}
            </span>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Vigencia</span>
            <span className="mt-0.5 block text-xs font-bold text-[#0F294A]">{tramite.vigencia}</span>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Canal</span>
            <span className="mt-0.5 block text-xs font-bold text-[#0F294A]">{tramite.canal}</span>
          </div>
        </div>
      </section>

      <div className="mt-6 grid grid-cols-1 gap-2 sm:grid-cols-3 sm:gap-4">
        {PASOS_META.map((p) => {
          const activo = paso === p.num;
          const completado = paso > p.num;
          return (
            <div
              key={p.num}
              className={`flex items-center gap-2.5 rounded-2xl border px-3.5 py-3 transition ${
                activo
                  ? "border-[#2563EB] bg-blue-50/70 text-[#0F294A]"
                  : completado
                    ? "border-emerald-200 bg-emerald-50/60 text-emerald-800"
                    : "border-slate-200 bg-white text-slate-400"
              }`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  activo
                    ? "bg-[#2563EB] text-white"
                    : completado
                      ? "bg-emerald-600 text-white"
                      : "bg-slate-100 text-slate-500"
                }`}
              >
                {completado ? "✓" : p.num}
              </span>
              <span className="text-xs font-semibold leading-tight">{p.titulo}</span>
            </div>
          );
        })}
      </div>
    </>
  );
}
