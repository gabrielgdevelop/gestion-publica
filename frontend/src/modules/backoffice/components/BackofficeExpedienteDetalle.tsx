"use client";

import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Calendar,
  CalendarCheck2,
  CheckCircle2,
  ClipboardCheck,
  CreditCard,
  Eye,
  Globe,
  History,
  KeyRound,
  Loader2,
  Send,
} from "lucide-react";
import { CustomSelect } from "@/core/ui/CustomSelect";
import { DocumentoVisorModal } from "@/core/ui/DocumentoVisorModal";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import type { SedeInstitucion } from "@/modules/motor-reglas/types/reglas.types";
import { BLOQUES_HORARIOS } from "@/modules/prevalidacion/components/ExpedienteCitaCard";
import type { SolicitudTramite } from "@/modules/prevalidacion/types/expediente.types";
import { BackofficeRevisionDocumentos } from "./BackofficeRevisionDocumentos";
import { PresidentialOtpModal } from "./PresidentialOtpModal";

const API_PUBLIC_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1";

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
  onVerificarPago?: (codigoOrden: string, aprobar: boolean, observacion?: string) => void;
  esSuperior?: boolean;
  sedesCita?: SedeInstitucion[];
  onAgendarCita?: (payload: {
    sede_id: string;
    fecha: string;
    bloque_horario: string;
    observacion?: string;
  }) => void;
  onAutorizarCitaSuperior?: (payload: {
    aprobar: boolean;
    nueva_fecha?: string;
    nuevo_bloque_horario?: string;
    observacion?: string;
  }) => void;
  onAutogestionCompletada?: (mensaje: string) => void;
  onVolverBandeja: () => void;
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
  onVerificarPago,
  esSuperior = false,
  sedesCita = [],
  onAgendarCita,
  onAutorizarCitaSuperior,
  onAutogestionCompletada,
  onVolverBandeja,
  onError,
}: BackofficeExpedienteDetalleProps) {
  const [mostrarOtpModal, setMostrarOtpModal] = useState(false);
  const [vistaInterna, setVistaInterna] = useState<"atender" | "historial">("atender");
  const [verCapturaPago, setVerCapturaPago] = useState(false);
  const [notaPago, setNotaPago] = useState("");
  const [sedeCitaId, setSedeCitaId] = useState("");
  const [fechaCita, setFechaCita] = useState("");
  const [bloqueCita, setBloqueCita] = useState(BLOQUES_HORARIOS[1]);
  const [notaCita, setNotaCita] = useState("");
  const [editandoReprogramar, setEditandoReprogramar] = useState(false);
  const [fechaCorregidaSup, setFechaCorregidaSup] = useState("");
  const [bloqueCorregidoSup, setBloqueCorregidoSup] = useState(BLOQUES_HORARIOS[1]);
  const [notaSuperior, setNotaSuperior] = useState("");
  const [modoCorregirSup, setModoCorregirSup] = useState(false);

  useEffect(() => {
    if (sedesCita.length > 0 && !sedeCitaId) {
      setSedeCitaId(String(solicitud.cita_taquilla?.sede.id || sedesCita[0].id));
    }
  }, [sedesCita, sedeCitaId, solicitud.cita_taquilla?.sede.id]);

  useEffect(() => {
    if (solicitud.cita_taquilla) {
      setFechaCita(solicitud.cita_taquilla.fecha);
      setBloqueCita(solicitud.cita_taquilla.bloque_horario);
      setEditandoReprogramar(false);
    }
  }, [solicitud.cita_taquilla]);

  const codEstado = solicitud.estado_actual.codigo;
  const pasoActual = obtenerPasoActual(codEstado);
  const es100Digital = (solicitud.tramite_canal || "").toLowerCase().includes("100% digital");
  const expedienteCerrado = ["FINALIZADA", "FINALIZADO", "RECHAZADA", "RECHAZADO"].includes(
    codEstado
  );
  const yaAprobado = ["APROBADO", "APROBADA"].includes(codEstado);

  const todosDocsConformes =
    solicitud.documentos.length > 0 &&
    solicitud.documentos.every((d) =>
      ["APROBADO", "EXONERADO_INTEROPERABILIDAD"].includes(d.estado.codigo)
    );

  const acciones: { codigo: string; etiqueta: string; tono: string }[] = (() => {
    if (pasoActual === 1 && todosDocsConformes && puedeAprobarDocs) {
      return [
        {
          codigo: "PREVALIDADA_QR",
          etiqueta: "Confirmar prevalidación y avanzar al Paso 2",
          tono: "bg-[#2563EB] text-white hover:bg-blue-700",
        },
      ];
    }
    if (codEstado === "PREVALIDADA_QR" || codEstado === "PREVALIDADO_QR") {
      if (es100Digital) {
        return [
          {
            codigo: "APROBADO",
            etiqueta: "Aprobar y emitir comprobante digital",
            tono: "bg-emerald-600 text-white hover:bg-emerald-700",
          },
          {
            codigo: "EN_TAQUILLA",
            etiqueta: "Pasar a revisión presencial en taquilla",
            tono: "border border-slate-300 bg-white text-[#0F294A] hover:bg-slate-50",
          },
        ];
      }
      return [
        {
          codigo: "EN_TAQUILLA",
          etiqueta: "Confirmar recepción directa en taquilla (sin cita)",
          tono: "border border-indigo-300 bg-white text-indigo-700 hover:bg-indigo-50",
        },
        {
          codigo: "APROBADO",
          etiqueta: "Aprobar directamente",
          tono: "border border-emerald-300 bg-white text-emerald-700 hover:bg-emerald-50",
        },
      ];
    }
    if (codEstado === "CITA_AGENDADA") {
      return [
        {
          codigo: "EN_TAQUILLA",
          etiqueta: "Atender cita en taquilla",
          tono: "bg-indigo-600 text-white hover:bg-indigo-700",
        },
      ];
    }
    if (codEstado === "EN_TAQUILLA") {
      return [
        {
          codigo: "APROBADO",
          etiqueta: "Emitir Aprobación y Notificar al Ciudadano",
          tono: "bg-emerald-600 text-white hover:bg-emerald-700",
        },
        {
          codigo: "RECHAZADA",
          etiqueta: "Rechazar Expediente",
          tono: "border border-rose-300 bg-white text-rose-700 hover:bg-rose-50",
        },
      ];
    }
    if (yaAprobado) {
      return [
        {
          codigo: "FINALIZADA",
          etiqueta: "Confirmar entrega y finalizar expediente",
          tono: "bg-[#0F294A] text-white hover:bg-slate-800",
        },
      ];
    }
    return [];
  })();

  const tituloPasoActual = (() => {
    if (codEstado === "RECHAZADA" || codEstado === "RECHAZADO") {
      return "Expediente rechazado";
    }
    if (pasoActual === 1) {
      return todosDocsConformes
        ? "Recaudos conformes · Listo para avanzar"
        : "Revisión de recaudos pendiente";
    }
    if (pasoActual === 2) return "Requisitos prevalidados";
    if (pasoActual === 3) return "Atención en taquilla y resolución";
    if (pasoActual === 3.5) return "Aprobado · Pendiente de entrega";
    return "Trámite finalizado y entregado";
  })();

  const guiaPasoTexto = (() => {
    if (pasoActual === 1) {
      return todosDocsConformes
        ? "Paso 1 de 4 · Todos los recaudos están aprobados. Confirma para avanzar al Paso 2 (Validación / Taquilla)."
        : "Paso 1 de 4 · Revisa los recaudos cargados por el ciudadano. Al aprobar todos, el expediente avanzará automáticamente al Paso 2.";
    }
    if (pasoActual === 2) {
      return es100Digital
        ? "Paso 2 de 4 · Recaudos conformes. Como este trámite es 100% digital, puedes emitir la aprobación ahora mismo para que el ciudadano descargue su comprobante."
        : "Paso 2 de 4 · Recaudos pre-validados. Confirma la recepción en taquilla o emite aprobación indicando las instrucciones de retiro.";
    }
    if (pasoActual === 3) {
      return "Paso 3 de 4 · Expediente en taquilla. Escribe las instrucciones de entrega o descarga para el ciudadano y emite la resolución.";
    }
    if (pasoActual === 3.5) {
      return "Paso 4 de 4 · Expediente aprobado y ciudadano notificado. Cuando se complete la entrega definitiva, finaliza el expediente.";
    }
    return "Expediente cerrado. Todas las actuaciones quedaron registradas en el historial.";
  })();

  return (
    <div className="space-y-5">
      {/* Barra superior de retorno + separación limpia entre Atención e Historial */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onVolverBandeja}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Volver a la bandeja de solicitudes
        </button>

        <div className="inline-flex rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setVistaInterna("atender")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              vistaInterna === "atender"
                ? "bg-white text-[#0F294A] shadow-xs"
                : "text-slate-600 hover:text-[#0F294A]"
            }`}
          >
            <ClipboardCheck className="h-3.5 w-3.5" />
            Atender solicitud
          </button>
          <button
            type="button"
            onClick={() => setVistaInterna("historial")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
              vistaInterna === "historial"
                ? "bg-white text-[#0F294A] shadow-xs"
                : "text-slate-600 hover:text-[#0F294A]"
            }`}
          >
            <History className="h-3.5 w-3.5" />
            Historial ({solicitud.historial_estados.length})
          </button>
        </div>
      </div>

      {/* Ficha resumida del expediente + Stepper */}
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
      </div>

      {vistaInterna === "atender" ? (
        <div className="grid gap-5 lg:grid-cols-12">
          {/* Columna izquierda: Revisión documental */}
          <div className="lg:col-span-7">
            <BackofficeRevisionDocumentos
              solicitud={solicitud}
              puedeAprobarDocs={puedeAprobarDocs}
              notasDoc={notasDoc}
              procesandoId={procesandoId}
              onNotaChange={onNotaDocChange}
              onRevisarDoc={onRevisarDoc}
              onError={onError}
            />
          </div>

          {/* Columna derecha: Comprobante de pago (si aplica) + Respuesta institucional */}
          <div className="space-y-4 lg:col-span-5">
            {Number(solicitud.tramite_monto_usd || 0) > 0 && (
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <CreditCard className="h-4 w-4 text-[#2563EB]" />
                    <h3 className="text-xs font-bold text-[#0F294A]">
                      Pago Móvil · BNC (0191)
                    </h3>
                  </div>
                  {solicitud.pago_movil?.estado_orden === "CONCILIADA" ? (
                    <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-bold text-emerald-700">
                      Verificado por funcionario
                    </span>
                  ) : solicitud.pago_movil?.estado_orden === "REPORTADA" ? (
                    <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-[10px] font-bold text-[#1D4ED8]">
                      Por verificar
                    </span>
                  ) : (
                    <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-[10px] font-bold text-amber-800">
                      Pendiente (${solicitud.tramite_monto_usd} USD)
                    </span>
                  )}
                </div>

                {solicitud.pago_movil?.numero_referencia ? (
                  <div className="mt-3 space-y-2 rounded-xl bg-slate-50 p-3 text-[11px]">
                    <div className="flex justify-between gap-2">
                      <span className="text-slate-500">Referencia:</span>
                      <span className="font-mono font-bold text-[#0F294A]">
                        {solicitud.pago_movil.numero_referencia}
                      </span>
                    </div>
                    <div className="flex justify-between gap-2">
                      <span className="text-slate-500">Monto:</span>
                      <span className="font-mono font-semibold text-[#0F294A]">
                        Bs. {solicitud.pago_movil.monto_bs} (${solicitud.pago_movil.monto_usd})
                      </span>
                    </div>
                    <div className="flex justify-between gap-2">
                      <span className="text-slate-500">Emisor:</span>
                      <span className="font-mono text-slate-700">
                        {solicitud.pago_movil.cedula_titular} · {solicitud.pago_movil.telefono_emisor}
                      </span>
                    </div>
                    {solicitud.pago_movil.tiene_captura && solicitud.pago_movil.reporte_id && (
                      <button
                        type="button"
                        onClick={() => setVerCapturaPago(true)}
                        className="mt-1 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-[#1D4ED8] transition hover:bg-blue-100"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Ver captura del Pago Móvil
                      </button>
                    )}

                    {solicitud.pago_movil.estado_orden === "REPORTADA" &&
                      puedeAprobarDocs &&
                      onVerificarPago && (
                        <div className="mt-2 space-y-2 border-t border-slate-200 pt-2.5">
                          <input
                            type="text"
                            value={notaPago}
                            onChange={(e) => setNotaPago(e.target.value)}
                            placeholder="Observación (obligatoria si rechazas el pago)..."
                            className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-[11px] text-slate-900 focus:border-[#2563EB] focus:outline-none"
                          />
                          <div className="grid grid-cols-2 gap-2">
                            <button
                              type="button"
                              disabled={procesandoId === `pago:${solicitud.pago_movil.codigo_orden}`}
                              onClick={() => {
                                onVerificarPago(
                                  solicitud.pago_movil!.codigo_orden,
                                  true,
                                  notaPago.trim()
                                );
                                setNotaPago("");
                              }}
                              className="inline-flex items-center justify-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-[11px] font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
                            >
                              {procesandoId === `pago:${solicitud.pago_movil.codigo_orden}` && (
                                <Loader2 className="h-3 w-3 animate-spin" />
                              )}
                              Validar pago
                            </button>
                            <button
                              type="button"
                              disabled={procesandoId === `pago:${solicitud.pago_movil.codigo_orden}`}
                              onClick={() => {
                                if (!notaPago.trim()) {
                                  onError(
                                    "Escribe el motivo para rechazar el comprobante de Pago Móvil."
                                  );
                                  return;
                                }
                                onVerificarPago(
                                  solicitud.pago_movil!.codigo_orden,
                                  false,
                                  notaPago.trim()
                                );
                                setNotaPago("");
                              }}
                              className="inline-flex items-center justify-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-[11px] font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50"
                            >
                              Rechazar pago
                            </button>
                          </div>
                        </div>
                      )}
                  </div>
                ) : (
                  <p className="mt-2 text-[11px] text-slate-500">
                    El ciudadano aún no ha cargado su referencia y captura de Pago Móvil desde el
                    asistente o Mi Panel.
                  </p>
                )}
              </div>
            )}

            <div
              className={`rounded-2xl border p-5 shadow-xs ${
                pasoActual >= 4
                  ? "border-emerald-200 bg-emerald-50/60"
                  : "border-slate-200 bg-white"
              }`}
            >
              <h3 className="text-sm font-bold text-[#0F294A]">{tituloPasoActual}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{guiaPasoTexto}</p>

              {solicitud.cita_taquilla?.estado_cita === "PENDIENTE_SUPERIOR" ? (
                <div className="mt-3 space-y-3 rounded-xl border border-amber-300 bg-amber-50/80 p-3.5 text-xs text-amber-950">
                  <div>
                    <p className="font-bold">Cita mayor a 1 año pendiente de autorización superior</p>
                    <p className="mt-1 text-[11px] text-amber-900">
                      Propuesta: <strong>{solicitud.cita_taquilla.fecha}</strong> (
                      {solicitud.cita_taquilla.bloque_horario}) en{" "}
                      <strong>{solicitud.cita_taquilla.sede.nombre}</strong>.
                    </p>
                    {solicitud.cita_taquilla.motivo_plazo_largo && (
                      <p className="mt-1 rounded-lg bg-white/80 px-2.5 py-1.5 text-[11px] text-slate-700">
                        {solicitud.cita_taquilla.motivo_plazo_largo}
                      </p>
                    )}
                  </div>

                  {esSuperior && onAutorizarCitaSuperior ? (
                    <div className="space-y-2.5 border-t border-amber-200 pt-2.5">
                      <input
                        type="text"
                        value={notaSuperior}
                        onChange={(e) => setNotaSuperior(e.target.value)}
                        placeholder="Observación de supervisión (opcional)..."
                        className="w-full rounded-lg border border-amber-200 bg-white px-2.5 py-1.5 text-[11px] text-slate-900 focus:border-[#2563EB] focus:outline-none"
                      />

                      {!modoCorregirSup ? (
                        <div className="flex flex-col gap-2">
                          <button
                            type="button"
                            disabled={procesandoId === "AUTORIZAR_CITA_SUPERIOR"}
                            onClick={() => {
                              onAutorizarCitaSuperior({
                                aprobar: true,
                                observacion: notaSuperior.trim(),
                              });
                              setNotaSuperior("");
                            }}
                            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
                          >
                            {procesandoId === "AUTORIZAR_CITA_SUPERIOR" && (
                              <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            )}
                            Autorizar fecha propuesta y notificar al ciudadano
                          </button>
                          <button
                            type="button"
                            onClick={() => setModoCorregirSup(true)}
                            className="inline-flex w-full items-center justify-center rounded-lg border border-amber-400 bg-white px-3 py-2 text-xs font-semibold text-amber-900 transition hover:bg-amber-100/60"
                          >
                            Rechazar plazo y asignar nueva fecha
                          </button>
                        </div>
                      ) : (
                        <div className="space-y-2 rounded-lg border border-amber-200 bg-white p-2.5">
                          <p className="text-[11px] font-bold text-[#0F294A]">
                            Modificar fecha asignada al ciudadano (máx. 1 año)
                          </p>
                          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                            <input
                              type="date"
                              required
                              min={new Date().toISOString().split("T")[0]}
                              max={
                                new Date(Date.now() + 365 * 86400 * 1000)
                                  .toISOString()
                                  .split("T")[0]
                              }
                              value={fechaCorregidaSup}
                              onChange={(e) => setFechaCorregidaSup(e.target.value)}
                              className="w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-900 focus:border-[#2563EB] focus:outline-none"
                            />
                            <CustomSelect
                              ariaLabel="Nuevo bloque horario"
                              value={bloqueCorregidoSup}
                              onChange={setBloqueCorregidoSup}
                              placeholder="Horario"
                              options={BLOQUES_HORARIOS.map((b) => ({ value: b, label: b }))}
                            />
                          </div>
                          <div className="flex gap-2">
                            <button
                              type="button"
                              disabled={
                                procesandoId === "AUTORIZAR_CITA_SUPERIOR" || !fechaCorregidaSup
                              }
                              onClick={() => {
                                onAutorizarCitaSuperior({
                                  aprobar: false,
                                  nueva_fecha: fechaCorregidaSup,
                                  nuevo_bloque_horario: bloqueCorregidoSup,
                                  observacion: notaSuperior.trim(),
                                });
                                setModoCorregirSup(false);
                                setNotaSuperior("");
                              }}
                              className="flex-1 rounded-lg bg-[#0F294A] px-3 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
                            >
                              Guardar fecha corregida
                            </button>
                            <button
                              type="button"
                              onClick={() => setModoCorregirSup(false)}
                              className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                            >
                              Cancelar
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className="text-[11px] font-medium text-amber-800">
                      Esperando evaluación del Jefe de Sede / Director o Presidente para confirmar o corregir esta fecha.
                    </p>
                  )}
                </div>
              ) : solicitud.cita_taquilla ? (
                <div className="mt-3 rounded-xl border border-blue-200 bg-blue-50/70 px-3.5 py-3 text-xs text-[#0F294A]">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-bold">Cita presencial asignada al ciudadano</p>
                    {codEstado === "CITA_AGENDADA" && sedesCita.length > 0 && (
                      <button
                        type="button"
                        onClick={() => setEditandoReprogramar((v) => !v)}
                        className="text-[11px] font-semibold text-[#2563EB] hover:underline"
                      >
                        {editandoReprogramar ? "Cancelar" : "Reprogramar"}
                      </button>
                    )}
                  </div>
                  <p className="mt-1 text-[11px] text-slate-600">
                    {solicitud.cita_taquilla.sede.nombre} · <strong>{solicitud.cita_taquilla.fecha}</strong> (
                    {solicitud.cita_taquilla.bloque_horario})
                  </p>
                </div>
              ) : null}

              {/* Asignación de cita presencial por el funcionario (flujo core en Paso 2) */}
              {!es100Digital &&
                onAgendarCita &&
                sedesCita.length > 0 &&
                solicitud.cita_taquilla?.estado_cita !== "PENDIENTE_SUPERIOR" &&
                (codEstado === "PREVALIDADA_QR" ||
                  codEstado === "PREVALIDADO_QR" ||
                  (codEstado === "CITA_AGENDADA" && editandoReprogramar)) && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!sedeCitaId || !fechaCita) return;
                      onAgendarCita({
                        sede_id: sedeCitaId,
                        fecha: fechaCita,
                        bloque_horario: bloqueCita,
                        observacion: notaCita.trim(),
                      });
                      setNotaCita("");
                    }}
                    className="mt-4 space-y-2.5 rounded-xl border border-blue-200 bg-blue-50/40 p-3.5"
                  >
                    <div className="flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
                      <Calendar className="h-3.5 w-3.5 text-[#2563EB]" />
                      {solicitud.cita_taquilla
                        ? "Reprogramar cita presencial"
                        : "Asignar cita presencial al ciudadano"}
                    </div>

                    <CustomSelect
                      searchable
                      ariaLabel="Sede institucional"
                      value={String(sedeCitaId)}
                      onChange={setSedeCitaId}
                      placeholder="Selecciona sede"
                      options={sedesCita.map((s) => ({
                        value: String(s.id),
                        label: s.nombre,
                        sublabel: `${s.direccion.municipio}, ${s.direccion.estado}`,
                      }))}
                    />

                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <input
                        type="date"
                        required
                        min={new Date().toISOString().split("T")[0]}
                        max="2031-12-31"
                        value={fechaCita}
                        onChange={(e) => setFechaCita(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-[#2563EB] focus:outline-none"
                      />
                      <CustomSelect
                        ariaLabel="Bloque horario"
                        value={bloqueCita}
                        onChange={setBloqueCita}
                        placeholder="Horario"
                        options={BLOQUES_HORARIOS.map((b) => ({ value: b, label: b }))}
                      />
                    </div>

                    {fechaCita &&
                      !esSuperior &&
                      new Date(fechaCita).getTime() > Date.now() + 365 * 86400 * 1000 && (
                        <p className="rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[11px] font-medium text-amber-900">
                          Esta fecha supera 1 año: debes indicar el motivo abajo y será examinada por tu superior antes de ejecutarse.
                        </p>
                      )}

                    <input
                      type="text"
                      value={notaCita}
                      onChange={(e) => setNotaCita(e.target.value)}
                      placeholder="Instrucciones o motivo (obligatorio si la fecha supera 1 año)..."
                      className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-[#2563EB] focus:outline-none"
                    />

                    <button
                      type="submit"
                      disabled={procesandoId === "CITA_AGENDADA" || !sedeCitaId || !fechaCita}
                      className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
                    >
                      {procesandoId === "CITA_AGENDADA" && (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      )}
                      {solicitud.cita_taquilla
                        ? "Guardar nueva fecha y notificar"
                        : "Asignar cita y notificar al ciudadano"}
                    </button>
                  </form>
                )}

              {acciones.length > 0 && (
                <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
                  <label className="flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
                    <Send className="h-3.5 w-3.5 text-[#2563EB]" />
                    Instrucciones / Respuesta para el ciudadano
                  </label>
                  <textarea
                    rows={3}
                    value={notaEstado}
                    onChange={(e) => onNotaEstadoChange(e.target.value)}
                    placeholder={
                      es100Digital
                        ? "Escribe las indicaciones para el ciudadano (se enviarán por correo y a su panel)..."
                        : "Indica horario, sede o requisitos de retiro para el ciudadano..."
                    }
                    className="min-h-[88px] max-h-[220px] w-full resize-y rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs text-slate-900 focus:border-[#2563EB] focus:bg-white focus:outline-none"
                  />
                  <div className="flex flex-col gap-2">
                    {acciones.map((accion) => (
                      <button
                        key={accion.codigo}
                        type="button"
                        disabled={procesandoId === accion.codigo}
                        onClick={() => onCambiarEstado(accion.codigo)}
                        className={`inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-4 py-2.5 text-xs font-semibold transition disabled:opacity-50 ${accion.tono}`}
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
                <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/80 p-3.5">
                  <p className="text-xs font-bold text-amber-950">
                    Autogestión Ejecutiva Auditada (Presidente)
                  </p>
                  <p className="mt-0.5 text-[11px] text-amber-800">
                    Requiere OTP al correo institucional y justificación escrita en Inspectoría.
                  </p>
                  <button
                    type="button"
                    onClick={() => setMostrarOtpModal(true)}
                    className="mt-2.5 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-amber-700"
                  >
                    <KeyRound className="h-3.5 w-3.5" />
                    Autogestión Ejecutiva (OTP)
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        /* Vista separada exclusivamente para Historial y trazabilidad */
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center gap-2">
            <History className="h-4 w-4 text-[#2563EB]" />
            <h3 className="text-sm font-bold text-[#0F294A]">
              Historial cronológico del expediente
            </h3>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Registro completo de cambios de estado, validaciones y actuaciones institucionales.
          </p>
          <ol className="mt-4 space-y-2.5 text-xs">
            {solicitud.historial_estados.map((h) => (
              <li
                key={h.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/80 px-4 py-3"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <EstadoBadge
                    codigo={h.estado_nuevo.codigo}
                    nombre={h.estado_nuevo.nombre}
                    colorUi={h.estado_nuevo.color_ui}
                  />
                  <span className="text-slate-700">{h.observacion}</span>
                </div>
                <span className="text-[11px] font-medium text-slate-400">{h.actor_nombre}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      <PresidentialOtpModal
        abierto={mostrarOtpModal}
        solicitudId={solicitud.id}
        codigoExpediente={solicitud.codigo_expediente}
        tramiteTitulo={solicitud.tramite_titulo}
        onCerrar={() => setMostrarOtpModal(false)}
        onCompletado={(msg) => onAutogestionCompletada?.(msg)}
      />

      <DocumentoVisorModal
        documentoId={null}
        urlPersonalizada={
          verCapturaPago && solicitud.pago_movil?.reporte_id
            ? `${API_PUBLIC_URL}/pagos/reportes/${solicitud.pago_movil.reporte_id}/captura/`
            : null
        }
        titulo={`Captura de Pago Móvil · Ref. ${solicitud.pago_movil?.numero_referencia || ""}`}
        nombreArchivo={solicitud.pago_movil?.captura_nombre || "captura-pago-movil.png"}
        onCerrar={() => setVerCapturaPago(false)}
      />
    </div>
  );
}
