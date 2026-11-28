"use client";

import { Building2, Clock, Wallet } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { TramiteDetalle } from "@/modules/motor-reglas/types/reglas.types";
import type { SolicitudTramite } from "../types/expediente.types";

const PASOS_META = [
  { num: 1, titulo: "Tu caso y requisitos", corto: "Requisitos" },
  { num: 2, titulo: "Validación con el ente", corto: "Validación" },
  { num: 3, titulo: "Recaudos y Pago", corto: "Recaudos" },
  { num: 4, titulo: "Comprobante QR", corto: "QR" },
];

interface AsistenteCabeceraProps {
  tramite: TramiteDetalle;
  solicitud: SolicitudTramite | null;
  paso: 1 | 2 | 3 | 4;
}

export function AsistenteCabecera({ tramite, solicitud, paso }: AsistenteCabeceraProps) {
  const pasoMetaActual = PASOS_META.find((p) => p.num === paso) || PASOS_META[0];
  const porcentaje = Math.round((paso / PASOS_META.length) * 100);

  return (
    <div className="mt-4 space-y-4">
      {/* Stepper SIEMPRE arriba a la altura natural de la vista */}
      <nav
        aria-label="Pasos del trámite"
        className="rounded-2xl border border-slate-200/90 bg-white p-3 shadow-xs sm:p-3.5"
      >
        {/* Vista compacta móvil */}
        <div className="sm:hidden">
          <div className="flex items-center justify-between gap-2 text-xs">
            <span className="font-bold text-[#0F294A]">
              Paso {paso} de {PASOS_META.length} · {pasoMetaActual.titulo}
            </span>
            <span className="font-mono text-[11px] font-bold text-[#2563EB]">{porcentaje}%</span>
          </div>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-[#2563EB] transition-all duration-300"
              style={{ width: `${porcentaje}%` }}
            />
          </div>
        </div>

        {/* Vista horizontal desktop */}
        <div className="hidden grid-cols-4 gap-2 sm:grid">
          {PASOS_META.map((p) => {
            const activo = paso === p.num;
            const completado = paso > p.num;
            return (
              <div
                key={p.num}
                className={`flex items-center gap-2 rounded-xl border px-3 py-2 transition ${
                  activo
                    ? "border-[#2563EB] bg-blue-50/70 text-[#0F294A]"
                    : completado
                      ? "border-emerald-200 bg-emerald-50/60 text-emerald-800"
                      : "border-transparent bg-slate-50/70 text-slate-400"
                }`}
              >
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                    activo
                      ? "bg-[#2563EB] text-white"
                      : completado
                        ? "bg-emerald-600 text-white"
                        : "bg-slate-200/80 text-slate-500"
                  }`}
                >
                  {completado ? "✓" : p.num}
                </span>
                <span className="truncate text-xs font-semibold leading-tight">{p.titulo}</span>
              </div>
            );
          })}
        </div>
      </nav>

      {/* Cabecera completa en Paso 1; cabecera compacta en Pasos 2-4 para no empujar el contenido hacia abajo */}
      {paso === 1 ? (
        <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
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
            </div>

            {solicitud && (
              <EstadoBadge
                codigo={solicitud.estado_actual.codigo}
                nombre={solicitud.estado_actual.nombre}
                colorUi={solicitud.estado_actual.color_ui}
              />
            )}
          </div>

          <h1 className="mt-3 text-xl font-bold tracking-tight text-[#0F294A] sm:text-2xl">
            {tramite.titulo}
          </h1>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
            {tramite.descripcion_corta}
          </p>

          <div className="mt-4 grid grid-cols-2 gap-2.5 border-t border-slate-100 pt-4 sm:grid-cols-4">
            <div className="rounded-xl bg-slate-50 px-3 py-2.5">
              <span className="block text-[11px] font-medium text-slate-400">Tiempo estimado</span>
              <span className="mt-0.5 flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
                <Clock className="h-3.5 w-3.5 shrink-0 text-[#2563EB]" />
                <span className="truncate">{tramite.tiempo_estimado}</span>
              </span>
            </div>
            <div className="rounded-xl bg-slate-50 px-3 py-2.5">
              <span className="block text-[11px] font-medium text-slate-400">Costo base</span>
              <span className="mt-0.5 flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
                <Wallet className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                <span className="truncate">{tramite.costo_base}</span>
              </span>
            </div>
            <div className="rounded-xl bg-slate-50 px-3 py-2.5">
              <span className="block text-[11px] font-medium text-slate-400">Vigencia</span>
              <span className="mt-0.5 block truncate text-xs font-bold text-[#0F294A]">
                {tramite.vigencia}
              </span>
            </div>
            <div className="rounded-xl bg-slate-50 px-3 py-2.5">
              <span className="block text-[11px] font-medium text-slate-400">Canal</span>
              <span className="mt-0.5 block truncate text-xs font-bold text-[#0F294A]">
                {tramite.canal}
              </span>
            </div>
          </div>
        </section>
      ) : (
        <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200/80 bg-white px-4 py-3 shadow-xs sm:px-5">
          <div className="flex min-w-0 items-center gap-2.5">
            <span className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-bold text-[#0F294A]">
              <Building2 className="h-3.5 w-3.5 text-[#2563EB]" />
              {tramite.institucion.siglas}
            </span>
            <h1 className="truncate text-sm font-bold text-[#0F294A] sm:text-base">
              {tramite.titulo}
            </h1>
          </div>

          {solicitud && (
            <EstadoBadge
              codigo={solicitud.estado_actual.codigo}
              nombre={solicitud.estado_actual.nombre}
              colorUi={solicitud.estado_actual.color_ui}
            />
          )}
        </section>
      )}
    </div>
  );
}
