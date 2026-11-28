"use client";

import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { SolicitudTramite } from "../types/expediente.types";

const PASOS_ESTADO = [
  {
    codigo: "BORRADOR",
    etiqueta: "Borrador",
    orden: 1,
    claseActiva: "border-slate-300 bg-slate-100 text-slate-700",
  },
  {
    codigo: "EN_REVISION_DOCS",
    etiqueta: "En revisión",
    orden: 3,
    claseActiva: "border-blue-200 bg-blue-50 text-blue-800",
  },
  {
    codigo: "PREVALIDADA_QR",
    etiqueta: "Pre-validado QR",
    orden: 5,
    claseActiva: "border-sky-200 bg-sky-50 text-sky-800",
  },
  {
    codigo: "CITA_AGENDADA",
    etiqueta: "Cita agendada",
    orden: 6,
    claseActiva: "border-indigo-200 bg-indigo-50 text-indigo-800",
  },
  {
    codigo: "EN_TAQUILLA",
    etiqueta: "En taquilla",
    orden: 7,
    claseActiva: "border-violet-200 bg-violet-50 text-violet-800",
  },
  {
    codigo: "FINALIZADA",
    etiqueta: "Finalizado",
    orden: 8,
    claseActiva: "border-emerald-300 bg-emerald-50 text-emerald-800",
  },
];

interface ExpedienteProgresoEstadosProps {
  solicitud: SolicitudTramite;
}

export function ExpedienteProgresoEstados({ solicitud }: ExpedienteProgresoEstadosProps) {
  const esObservada = ["OBSERVADA", "SUBSANACION_REQUERIDA"].includes(
    solicitud.estado_actual.codigo
  );
  const esRechazada = ["RECHAZADA", "RECHAZADO"].includes(solicitud.estado_actual.codigo);

  const indiceActual = (() => {
    if (esRechazada) return 0;
    const idx = PASOS_ESTADO.findIndex(
      (st) =>
        solicitud.estado_actual.codigo === st.codigo ||
        (st.codigo === "EN_REVISION_DOCS" && solicitud.estado_actual.codigo === "EN_REVISION") ||
        (st.codigo === "PREVALIDADA_QR" && solicitud.estado_actual.codigo === "PREVALIDADO_QR") ||
        (st.codigo === "FINALIZADA" &&
          ["APROBADO", "APROBADA", "FINALIZADO", "FINALIZADA"].includes(
            solicitud.estado_actual.codigo
          ))
    );
    if (idx >= 0) return idx;
    let ultimo = 0;
    PASOS_ESTADO.forEach((st, i) => {
      if (solicitud.estado_actual.orden >= st.orden) ultimo = i;
    });
    return ultimo;
  })();

  const porcentajeMovil = esRechazada
    ? 100
    : Math.round(((indiceActual + 1) / PASOS_ESTADO.length) * 100);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-bold text-[#0F294A]">Estado actual de tu trámite</h2>
        <EstadoBadge
          codigo={solicitud.estado_actual.codigo}
          nombre={solicitud.estado_actual.nombre}
          colorUi={solicitud.estado_actual.color_ui}
        />
      </div>

      {esObservada && (
        <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
          Un funcionario observó uno de tus recaudos. Reemplaza el archivo marcado abajo para retomar la revisión sin perder tu expediente.
        </p>
      )}

      {/* Vista móvil compacta: barra de progreso sin ocupar media pantalla */}
      <div className="mt-3.5 sm:hidden">
        <div className="flex items-center justify-between text-xs">
          <span className="font-semibold text-[#0F294A]">
            {esRechazada
              ? "Trámite rechazado"
              : `Etapa ${indiceActual + 1} de ${PASOS_ESTADO.length} · ${PASOS_ESTADO[indiceActual].etiqueta}`}
          </span>
          <span className="font-mono text-[11px] font-bold text-[#2563EB]">
            {porcentajeMovil}%
          </span>
        </div>
        <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className={`h-full rounded-full transition-all duration-300 ${
              esRechazada ? "bg-rose-500" : "bg-[#2563EB]"
            }`}
            style={{ width: `${porcentajeMovil}%` }}
          />
        </div>
      </div>

      {/* Vista desktop: 6 etapas en línea */}
      <div className="mt-4 hidden gap-2 sm:grid sm:grid-cols-6">
        {PASOS_ESTADO.map((st, idx) => {
          const alcanzado = !esRechazada && solicitud.estado_actual.orden >= st.orden;
          const esActual = idx === indiceActual && !esRechazada;

          return (
            <div
              key={st.codigo}
              className={`rounded-xl border px-2.5 py-2 text-center transition ${
                alcanzado
                  ? `${st.claseActiva} ${esActual ? "ring-2 ring-offset-1 ring-current/25 font-bold" : ""}`
                  : "border-slate-200 bg-slate-50/50 text-slate-400"
              }`}
            >
              <span className="block font-mono text-[10px] font-bold">
                {alcanzado ? "✓" : `0${idx + 1}`}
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
