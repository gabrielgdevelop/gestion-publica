"use client";

import { ArrowRight, ShieldCheck } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { ResumenCruceOnceOnly } from "@/modules/interoperabilidad/types/interoperabilidad.types";
import type { SolicitudTramite } from "../types/expediente.types";

interface AsistentePasoValidacionProps {
  solicitud: SolicitudTramite;
  cruce: ResumenCruceOnceOnly | null;
  onContinuar: () => void;
}

export function AsistentePasoValidacion({
  solicitud,
  cruce,
  onContinuar,
}: AsistentePasoValidacionProps) {
  return (
    <div className="animate-step-enter mt-6 space-y-6">
      <div className="rounded-3xl border border-emerald-200 bg-gradient-to-br from-emerald-50/90 to-white p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-800">
              <ShieldCheck className="h-4 w-4" />
              Validación directa con el ente completada
            </span>
            <h2 className="mt-3 text-xl font-bold text-[#0F294A]">
              Expediente <span className="font-mono">{solicitud.codigo_expediente}</span>
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              {cruce ? (
                <>
                  De <strong>{cruce.total_requisitos}</strong> recaudos tradicionales,{" "}
                  <strong className="text-emerald-700">
                    {cruce.exonerados_interoperabilidad} fueron validados automáticamente
                  </strong>{" "}
                  con los entes emisores. Solo debes adjuntar{" "}
                  <strong>{cruce.pendientes_por_adjuntar}</strong> en formato digital.
                </>
              ) : (
                "Consultando entes del Estado..."
              )}
            </p>
          </div>
          <button
            type="button"
            onClick={onContinuar}
            className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
          >
            Continuar a carga de recaudos y QR
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-2">
        {cruce?.detalle.map((item) => (
          <div
            key={item.documento_id}
            className={`rounded-2xl border p-4 ${
              item.exonerado ? "border-emerald-200 bg-emerald-50/40" : "border-slate-200 bg-white"
            }`}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-sm font-bold text-[#0F294A]">{item.requisito}</p>
                {item.ente_emisor && (
                  <p className="text-[11px] font-semibold text-slate-500">
                    Ente consultado: {item.ente_emisor}
                  </p>
                )}
              </div>
              <EstadoBadge codigo={item.estado} />
            </div>
            <p className="mt-2 text-xs text-slate-600">{item.mensaje}</p>
            {item.codigo_verificacion && (
              <p className="mt-1 font-mono text-[10px] text-emerald-700">
                Código de verificación: {item.codigo_verificacion}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
