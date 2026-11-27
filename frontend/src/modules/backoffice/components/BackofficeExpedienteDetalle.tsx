"use client";

import { useState } from "react";
import { History, KeyRound, Loader2 } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { SolicitudTramite } from "@/modules/prevalidacion/types/expediente.types";
import { BackofficeRevisionDocumentos } from "./BackofficeRevisionDocumentos";
import { PresidentialOtpModal } from "./PresidentialOtpModal";

const SIGUIENTES_ESTADOS: Record<string, { codigo: string; etiqueta: string; tono: string }[]> = {
  PREVALIDADA_QR: [
    { codigo: "EN_TAQUILLA", etiqueta: "Recibir en Taquilla", tono: "bg-indigo-600 hover:bg-indigo-700" },
  ],
  CITA_AGENDADA: [
    {
      codigo: "EN_TAQUILLA",
      etiqueta: "Atender Cita en Taquilla",
      tono: "bg-indigo-600 hover:bg-indigo-700",
    },
  ],
  EN_TAQUILLA: [
    { codigo: "APROBADO", etiqueta: "Emitir Aprobación", tono: "bg-emerald-600 hover:bg-emerald-700" },
    { codigo: "RECHAZADA", etiqueta: "Rechazar Expediente", tono: "bg-rose-600 hover:bg-rose-700" },
  ],
  APROBADO: [
    {
      codigo: "FINALIZADA",
      etiqueta: "Marcar Entregado / Finalizar",
      tono: "bg-[#0F294A] hover:bg-slate-800",
    },
  ],
  APROBADA: [
    {
      codigo: "FINALIZADA",
      etiqueta: "Marcar Entregado / Finalizar",
      tono: "bg-[#0F294A] hover:bg-slate-800",
    },
  ],
};

interface BackofficeExpedienteDetalleProps {
  solicitud: SolicitudTramite;
  puedeAprobarDocs: boolean;
  puedeAutogestionEjecutiva?: boolean;
  notaEstado: string;
  notasDoc: Record<string, string>;
  procesandoId: string | null;
  onNotaEstadoChange: (value: string) => void;
  onNotaDocChange: (docId: string, value: string) => void;
  onCambiarEstado: (estadoCodigo: string) => void;
  onRevisarDoc: (docId: string, estadoCodigo: "APROBADO" | "RECHAZADO") => void;
  onAutogestionCompletada?: (mensaje: string) => void;
  onError: (mensaje: string) => void;
}

export function BackofficeExpedienteDetalle({
  solicitud,
  puedeAprobarDocs,
  puedeAutogestionEjecutiva = false,
  notaEstado,
  notasDoc,
  procesandoId,
  onNotaEstadoChange,
  onNotaDocChange,
  onCambiarEstado,
  onRevisarDoc,
  onAutogestionCompletada,
  onError,
}: BackofficeExpedienteDetalleProps) {
  const [mostrarOtpModal, setMostrarOtpModal] = useState(false);
  const acciones = SIGUIENTES_ESTADOS[solicitud.estado_actual.codigo];
  const expedienteCerrado = ["APROBADO", "APROBADA", "FINALIZADA", "RECHAZADA"].includes(
    solicitud.estado_actual.codigo
  );

  return (
    <div className="space-y-5 lg:col-span-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <span className="font-mono text-sm font-bold text-[#2563EB]">
              {solicitud.codigo_expediente}
            </span>
            <h2 className="text-lg font-bold text-[#0F294A]">{solicitud.tramite_titulo}</h2>
            <p className="text-xs text-slate-600">
              Solicitante: <strong>{solicitud.solicitante.nombre}</strong> (
              {solicitud.solicitante.documento}) · Reglas {solicitud.version_tramite}
            </p>
          </div>
          <EstadoBadge
            codigo={solicitud.estado_actual.codigo}
            nombre={solicitud.estado_actual.nombre}
            colorUi={solicitud.estado_actual.color_ui}
          />
        </div>

        {acciones && (
          <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <label className="block text-[11px] font-bold text-[#0F294A]">
              Nota de actuación institucional (queda registrada en el historial)
            </label>
            <input
              type="text"
              value={notaEstado}
              onChange={(e) => onNotaEstadoChange(e.target.value)}
              placeholder="Ej. Verificado en taquilla con documento original..."
              className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900"
            />
            <div className="mt-3 flex flex-wrap gap-2">
              {acciones.map((accion) => (
                <button
                  key={accion.codigo}
                  type="button"
                  disabled={procesandoId === accion.codigo}
                  onClick={() => onCambiarEstado(accion.codigo)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold text-white transition disabled:opacity-50 ${accion.tono}`}
                >
                  {procesandoId === accion.codigo && (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  )}
                  {accion.etiqueta}
                </button>
              ))}
            </div>
          </div>
        )}

        {puedeAutogestionEjecutiva && !expedienteCerrado && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3">
            <div className="text-xs text-amber-950">
              <p className="font-bold">Autogestión Ejecutiva Auditada (Presidente)</p>
              <p className="mt-0.5 text-[11px] text-amber-800">
                Requiere OTP al correo institucional y justificación escrita registrada en Inspectoría.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setMostrarOtpModal(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-amber-700"
            >
              <KeyRound className="h-3.5 w-3.5" />
              Autogestión Ejecutiva (OTP)
            </button>
          </div>
        )}
      </div>

      <PresidentialOtpModal
        abierto={mostrarOtpModal}
        solicitudId={solicitud.id}
        codigoExpediente={solicitud.codigo_expediente}
        tramiteTitulo={solicitud.tramite_titulo}
        onCerrar={() => setMostrarOtpModal(false)}
        onCompletado={(msg) => onAutogestionCompletada?.(msg)}
      />

      <BackofficeRevisionDocumentos
        solicitud={solicitud}
        puedeAprobarDocs={puedeAprobarDocs}
        notasDoc={notasDoc}
        procesandoId={procesandoId}
        onNotaChange={onNotaDocChange}
        onRevisarDoc={onRevisarDoc}
        onError={onError}
      />

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-[#2563EB]" />
          <h3 className="text-sm font-bold text-[#0F294A]">Historial del expediente</h3>
        </div>
        <ol className="mt-3 space-y-2.5 text-xs">
          {solicitud.historial_estados.map((h) => (
            <li
              key={h.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 px-3 py-2"
            >
              <div>
                <EstadoBadge
                  codigo={h.estado_nuevo.codigo}
                  nombre={h.estado_nuevo.nombre}
                  colorUi={h.estado_nuevo.color_ui}
                />
                <span className="ml-2 text-slate-700">{h.observacion}</span>
              </div>
              <span className="text-[11px] text-slate-400">{h.actor_nombre}</span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
