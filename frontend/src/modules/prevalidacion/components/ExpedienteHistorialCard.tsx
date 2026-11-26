"use client";

import { CheckCircle2, Clock, History, ShieldCheck } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { SolicitudTramite } from "../types/expediente.types";

function formatearFecha(iso: string): string {
  try {
    return new Date(iso).toLocaleString("es-VE", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}

interface ExpedienteHistorialCardProps {
  solicitud: SolicitudTramite;
}

export function ExpedienteHistorialCard({ solicitud }: ExpedienteHistorialCardProps) {
  return (
    <>
      {solicitud.verificaciones && solicitud.verificaciones.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            <h2 className="text-sm font-bold text-[#0F294A]">
              Verificaciones realizadas ({solicitud.verificaciones.length})
            </h2>
          </div>
          <div className="mt-3 space-y-2">
            {solicitud.verificaciones.map((v) => (
              <div
                key={v.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 text-xs"
              >
                <div>
                  <p className="font-semibold text-[#0F294A]">{v.observacion}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {v.institucion_siglas || "Sistema"} · Código:{" "}
                    <span className="font-mono">{v.codigo_verificacion}</span>
                  </p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                    v.resultado === "VALIDA"
                      ? "bg-emerald-50 text-emerald-700"
                      : v.resultado === "RECHAZADA"
                        ? "bg-rose-50 text-rose-700"
                        : "bg-amber-50 text-amber-800"
                  }`}
                >
                  {v.resultado}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-[#2563EB]" />
          <h2 className="text-sm font-bold text-[#0F294A]">
            Línea de tiempo auditable ({solicitud.historial_estados.length} eventos)
          </h2>
        </div>

        <ol className="mt-4 space-y-4 border-l-2 border-slate-200 pl-4">
          {solicitud.historial_estados.map((item) => (
            <li key={item.id} className="relative">
              <span className="absolute -left-[23px] top-1 flex h-3 w-3 items-center justify-center rounded-full bg-[#2563EB] ring-4 ring-white" />
              <div className="flex flex-wrap items-center gap-2">
                <EstadoBadge
                  codigo={item.estado_nuevo.codigo}
                  nombre={item.estado_nuevo.nombre}
                  colorUi={item.estado_nuevo.color_ui}
                />
                {item.institucion_siglas && (
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-600">
                    {item.institucion_siglas}
                  </span>
                )}
                <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                  <Clock className="h-3 w-3" />
                  {formatearFecha(item.creado_en)}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-700">{item.observacion}</p>
              <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-400">
                <CheckCircle2 className="h-3 w-3" />
                Ejecutado por: {item.actor_nombre}
              </p>
            </li>
          ))}
        </ol>
      </section>
    </>
  );
}
