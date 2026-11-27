"use client";

import { useState } from "react";
import {
  CalendarCheck2,
  CheckCircle2,
  Globe,
  History,
  KeyRound,
  Loader2,
  Send,
  Sparkles,
} from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { SolicitudTramite } from "@/modules/prevalidacion/types/expediente.types";
import { BackofficeRevisionDocumentos } from "./BackofficeRevisionDocumentos";
import { PresidentialOtpModal } from "./PresidentialOtpModal";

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

const PASOS_OPERATIVOS = [
  { id: 1, titulo: "Revisión documental", desc: "Validar recaudos adjuntos" },
  { id: 2, titulo: "Validación / Taquilla", desc: "Confirmar cita o trámite digital" },
  { id: 3, titulo: "Resolución y aviso", desc: "Aprobar e indicar retiro/descarga" },
  { id: 4, titulo: "Entregado / Cierre", desc: "Expediente culminado" },
];

function obtenerPasoActual(codigoEstado: string): number {
  switch (codigoEstado) {
    case "BORRADOR":
    case "PENDIENTE_PAGO":
    case "EN_REVISION":
    case "EN_REVISION_DOCS":
    case "OBSERVADA":
    case "SUBSANACION_REQUERIDA":
      return 1;
    case "PREVALIDADA_QR":
    case "PREVALIDADO_QR":
    case "CITA_AGENDADA":
      return 2;
    case "EN_TAQUILLA":
      return 3;
    case "APROBADO":
    case "APROBADA":
      return 3.5;
    case "FINALIZADA":
    case "FINALIZADO":
      return 4;
    default:
      return 1;
  }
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

  const codEstado = solicitud.estado_actual.codigo;
  const pasoActual = obtenerPasoActual(codEstado);
  const es100Digital = (solicitud.tramite_canal || "").toLowerCase().includes("100% digital");
  const expedienteCerrado = ["FINALIZADA", "FINALIZADO", "RECHAZADA", "RECHAZADO"].includes(
    codEstado
  );
  const yaAprobado = ["APROBADO", "APROBADA"].includes(codEstado);

  // Acciones contextuales según la etapa actual y si el trámite es 100% digital o presencial
  const acciones: { codigo: string; etiqueta: string; tono: string }[] = (() => {
    if (codEstado === "PREVALIDADA_QR" || codEstado === "PREVALIDADO_QR") {
      if (es100Digital) {
        return [
          {
            codigo: "APROBADO",
            etiqueta: "Aprobar y emitir comprobante digital",
            tono: "bg-emerald-600 hover:bg-emerald-700",
          },
          {
            codigo: "EN_TAQUILLA",
            etiqueta: "Pasar a revisión presencial en taquilla",
            tono: "bg-indigo-600 hover:bg-indigo-700",
          },
        ];
      }
      return [
        {
          codigo: "EN_TAQUILLA",
          etiqueta: "Confirmar recepción en taquilla",
          tono: "bg-indigo-600 hover:bg-indigo-700",
        },
        {
          codigo: "APROBADO",
          etiqueta: "Aprobar directamente",
          tono: "bg-emerald-600 hover:bg-emerald-700",
        },
      ];
    }
    if (codEstado === "CITA_AGENDADA") {
      return [
        {
          codigo: "EN_TAQUILLA",
          etiqueta: "Atender cita en taquilla",
          tono: "bg-indigo-600 hover:bg-indigo-700",
        },
      ];
    }
    if (codEstado === "EN_TAQUILLA") {
      return [
        {
          codigo: "APROBADO",
          etiqueta: "Emitir Aprobación y Notificar al Ciudadano",
          tono: "bg-emerald-600 hover:bg-emerald-700",
        },
        {
          codigo: "RECHAZADA",
          etiqueta: "Rechazar Expediente",
          tono: "bg-rose-600 hover:bg-rose-700",
        },
      ];
    }
    if (yaAprobado) {
      return [
        {
          codigo: "FINALIZADA",
          etiqueta: "Confirmar entrega y finalizar expediente",
          tono: "bg-[#0F294A] hover:bg-slate-800",
        },
      ];
    }
    return [];
  })();

  const plantillasInstruccion = es100Digital
    ? [
        `Tu trámite (${solicitud.tramite_titulo}) fue aprobado. Ya puedes descargar tu comprobante oficial PDF con código QR desde Mi Panel.`,
        `Validación completada con éxito. No necesitas acudir a sede física; tu documento digital ya está disponible en TrámitesVE.`,
      ]
    : [
        `Aprobado. Retira tu documento original en sede presentando tu código QR y cédula laminada de lunes a viernes (8:00 AM - 2:00 PM).`,
        `Recaudos conformes en taquilla. Tu documento estará listo para retiro en 48 horas hábiles en la sede asignada.`,
      ];

  const guiaPasoTexto = (() => {
    if (pasoActual === 1) {
      return "Paso 1 de 4 · Revisa los recaudos cargados por el ciudadano en la sección inferior. Al aprobar todos, el expediente avanzará automáticamente al Paso 2.";
    }
    if (pasoActual === 2) {
      return es100Digital
        ? "Paso 2 de 4 · Todos los recaudos están conformes. Como este trámite es 100% digital, puedes emitir la aprobación final y enviarle el aviso de descarga al ciudadano ahora mismo."
        : "Paso 2 de 4 · Todos los recaudos fueron pre-validados. Revisa si el ciudadano agendó cita y confírmalo en taquilla o emite aprobación indicando horario de retiro.";
    }
    if (pasoActual === 3) {
      return "Paso 3 de 4 · Expediente en taquilla. Escribe las instrucciones claras de entrega o descarga para el ciudadano (le llegarán por correo y a su panel) y emite la aprobación.";
    }
    if (pasoActual === 3.5) {
      return "Paso 4 de 4 · Expediente aprobado y ciudadano notificado. Cuando se confirme la entrega o emisión definitiva, haz clic en finalizar para cerrar el expediente.";
    }
    return "Expediente finalizado. Todas las actuaciones quedaron selladas en el historial institucional.";
  })();

  return (
    <div className="space-y-5 lg:col-span-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-bold text-[#2563EB]">
                {solicitud.codigo_expediente}
              </span>
              {solicitud.tramite_canal && (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                    es100Digital
                      ? "bg-teal-50 text-teal-700"
                      : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {es100Digital ? (
                    <Globe className="h-3 w-3" />
                  ) : (
                    <CalendarCheck2 className="h-3 w-3" />
                  )}
                  {solicitud.tramite_canal}
                </span>
              )}
            </div>
            <h2 className="mt-1 text-lg font-bold text-[#0F294A]">{solicitud.tramite_titulo}</h2>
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

        {/* Stepper Operativo de 4 Fases */}
        <ol className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {PASOS_OPERATIVOS.map((paso) => {
            const completado = pasoActual > paso.id || (pasoActual === 4 && paso.id === 4);
            const activo =
              (pasoActual === paso.id && pasoActual < 4) ||
              (pasoActual === 3.5 && paso.id === 4);
            return (
              <li
                key={paso.id}
                className={`rounded-xl border px-3 py-2.5 transition-all ${
                  completado
                    ? "border-emerald-200 bg-emerald-50/70"
                    : activo
                      ? "border-[#2563EB] bg-blue-50/80 ring-2 ring-[#2563EB]/15"
                      : "border-slate-200 bg-slate-50/50 opacity-70"
                }`}
              >
                <div className="flex items-center gap-1.5">
                  {completado ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                  ) : (
                    <span
                      className={`inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[10px] font-bold ${
                        activo
                          ? "bg-[#2563EB] text-white"
                          : "bg-slate-200 text-slate-600"
                      }`}
                    >
                      {paso.id}
                    </span>
                  )}
                  <span
                    className={`truncate text-[11px] font-bold ${
                      completado
                        ? "text-emerald-800"
                        : activo
                          ? "text-[#0F294A]"
                          : "text-slate-500"
                    }`}
                  >
                    {paso.titulo}
                  </span>
                </div>
                <p className="mt-1 text-[10px] leading-snug text-slate-500">{paso.desc}</p>
              </li>
            );
          })}
        </ol>

        {/* Guía clara del paso actual */}
        <div
          className={`mt-4 rounded-xl border px-4 py-3 text-xs leading-relaxed ${
            pasoActual >= 4
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-blue-200 bg-blue-50/70 text-[#0F294A]"
          }`}
        >
          <p className="font-semibold">{guiaPasoTexto}</p>
          {solicitud.cita_taquilla && (
            <p className="mt-1 text-[11px] text-slate-600">
              Cita presencial agendada:{" "}
              <strong>{solicitud.cita_taquilla.sede.nombre}</strong> ·{" "}
              {solicitud.cita_taquilla.fecha} ({solicitud.cita_taquilla.bloque_horario})
            </p>
          )}
        </div>

        {/* Panel de acción del paso actual */}
        {acciones.length > 0 && (
          <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50/80 p-4">
            <label className="flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
              <Send className="h-3.5 w-3.5 text-[#2563EB]" />
              Instrucciones / Mensaje para el ciudadano (se envía por correo y aparece en su panel)
            </label>

            {/* Plantillas rápidas de 1 clic */}
            <div className="mt-2 flex flex-wrap gap-1.5">
              {plantillasInstruccion.map((tpl, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => onNotaEstadoChange(tpl)}
                  className="inline-flex items-center gap-1 rounded-full border border-blue-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-[#1D4ED8] transition hover:bg-blue-50"
                >
                  <Sparkles className="h-3 w-3" />
                  Usar plantilla {idx + 1}
                </button>
              ))}
            </div>

            <textarea
              rows={2}
              value={notaEstado}
              onChange={(e) => onNotaEstadoChange(e.target.value)}
              placeholder={
                es100Digital
                  ? "Ej. Tu RIF digital fue aprobado. Descarga tu comprobante oficial PDF con QR desde Mi Panel."
                  : "Ej. Aprobado. Puedes retirar tu documento el jueves de 8:00 AM a 2:00 PM en sede con tu cédula y QR."
              }
              className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-[#2563EB] focus:outline-none"
            />
            <div className="mt-3 flex flex-wrap gap-2">
              {acciones.map((accion) => (
                <button
                  key={accion.codigo}
                  type="button"
                  disabled={procesandoId === accion.codigo}
                  onClick={() => onCambiarEstado(accion.codigo)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold text-white transition disabled:opacity-50 ${accion.tono}`}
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

        {puedeAutogestionEjecutiva && !expedienteCerrado && !yaAprobado && (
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
