"use client";

import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { SolicitudTramite } from "../types/expediente.types";

const PASOS_ESTADO = [
  { codigo: "BORRADOR", etiqueta: "Borrador", orden: 1 },
  { codigo: "EN_REVISION_DOCS", etiqueta: "En revisión", orden: 2 },
  { codigo: "PREVALIDADA_QR", etiqueta: "Pre-validado QR", orden: 4 },
  { codigo: "CITA_AGENDADA", etiqueta: "Cita agendada", orden: 5 },
  { codigo: "EN_TAQUILLA", etiqueta: "En taquilla", orden: 6 },
  { codigo: "FINALIZADA", etiqueta: "Finalizado", orden: 9 },
];

interface ExpedienteProgresoEstadosProps {
  solicitud: SolicitudTramite;
}

export function ExpedienteProgresoEstados({ solicitud }: ExpedienteProgresoEstadosProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-bold text-[#0F294A]">Estado actual de tu trámite</h2>
        <EstadoBadge
          codigo={solicitud.estado_actual.codigo}
          nombre={solicitud.estado_actual.nombre}
          colorUi={solicitud.estado_actual.color_ui}
        />
      </div>

      {solicitud.estado_actual.codigo === "OBSERVADA" && (
        <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
          Un funcionario observó uno de tus recaudos. Reemplaza el archivo marcado abajo para retomar la revisión sin perder tu expediente.
        </p>
      )}

      <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-6">
        {PASOS_ESTADO.map((st, idx) => {
          const completado =
            solicitud.estado_actual.orden >= st.orden &&
            solicitud.estado_actual.codigo !== "RECHAZADA";
          return (
            <div
              key={st.codigo}
              className={`rounded-xl border px-2.5 py-2 text-center transition ${
                completado
                  ? "border-emerald-200 bg-emerald-50/70 text-emerald-800"
                  : "border-slate-200 bg-slate-50/60 text-slate-400"
              }`}
            >
              <span className="block font-mono text-[10px] font-bold">
                {completado ? "✓" : `0${idx + 1}`}
              </span>
              <span className="mt-0.5 block text-[11px] font-semibold leading-tight">
                {st.etiqueta}
              </span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
