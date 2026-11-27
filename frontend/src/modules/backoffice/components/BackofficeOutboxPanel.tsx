"use client";

import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  RefreshCw,
  Server,
} from "lucide-react";
import {
  listarEventosOutbox,
  reintentarEventoOutbox,
  type EventoOutboxItem,
} from "../services/backoffice.service";

interface BackofficeOutboxPanelProps {
  onError: (mensaje: string | null) => void;
}

function formatearFecha(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("es-VE", {
      dateStyle: "short",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}

export function BackofficeOutboxPanel({ onError }: BackofficeOutboxPanelProps) {
  const [eventos, setEventos] = useState<EventoOutboxItem[]>([]);
  const [cargando, setCargando] = useState(true);
  const [reintentandoId, setReintentandoId] = useState<number | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const cargar = async () => {
    setCargando(true);
    onError(null);
    try {
      const res = await listarEventosOutbox();
      setEventos(res.eventos || []);
    } catch (err: unknown) {
      onError(
        err instanceof Error
          ? err.message
          : "No pudimos cargar el estado de los envíos en este momento. Intenta nuevamente en unos segundos."
      );
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleReintentar = async (eventoId: number) => {
    setReintentandoId(eventoId);
    setAviso(null);
    onError(null);
    try {
      const res = await reintentarEventoOutbox(eventoId);
      setEventos((prev) =>
        prev.map((ev) =>
          ev.id === eventoId
            ? {
                ...ev,
                estado: res.estado,
                intentos: res.intentos,
                respuesta_ente: res.respuesta_ente,
                ultimo_error: res.ultimo_error,
              }
            : ev
        )
      );
      setAviso(
        res.estado === "ENVIADO"
          ? `Evento #${eventoId} sincronizado exitosamente con el ente federado.`
          : `Evento #${eventoId} reintentado (estado actual: ${res.estado}).`
      );
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No se pudo reintentar la sincronización.");
    } finally {
      setReintentandoId(null);
    }
  };

  const totalEnviados = eventos.filter((e) => e.estado === "ENVIADO").length;
  const totalPendientes = eventos.filter((e) => e.estado !== "ENVIADO").length;

  return (
    <section className="mt-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <Server className="h-4 w-4 text-[#2563EB]" />
            <h2 className="text-base font-bold text-[#0F294A]">
              Sincronización con Entes Públicos
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Registro de trámites y documentos enviados a cada institución. Si un organismo presenta
            fallas temporales, puedes reintentar el envío de forma segura sin duplicar información.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
            Enviados: {totalEnviados}
          </span>
          <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
            En cola / Fallidos: {totalPendientes}
          </span>
          <button
            type="button"
            onClick={cargar}
            disabled={cargando}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${cargando ? "animate-spin" : ""}`} />
            Actualizar
          </button>
        </div>
      </div>

      {aviso && (
        <div className="flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {aviso}
        </div>
      )}

      {cargando ? (
        <div className="flex items-center justify-center gap-2 rounded-2xl border border-slate-200 bg-white py-16 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
          Consultando el estado de los envíos...
        </div>
      ) : eventos.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white py-14 text-center">
          <p className="text-sm font-bold text-[#0F294A]">
            Aún no hay envíos registrados para tu institución
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Cuando se apruebe un expediente o documento, su registro de envío aparecerá aquí.
          </p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Referencia de envío</th>
                  <th className="px-4 py-3">Ente Destino</th>
                  <th className="px-4 py-3">Estado</th>
                  <th className="px-4 py-3">Intentos</th>
                  <th className="px-4 py-3">Registro / Error</th>
                  <th className="px-4 py-3">Fecha</th>
                  <th className="px-4 py-3 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {eventos.map((ev) => {
                  const enviado = ev.estado === "ENVIADO";
                  const fallido = ev.estado === "FALLIDO";
                  const numReg =
                    ev.respuesta_ente && typeof ev.respuesta_ente["numero_registro"] === "string"
                      ? String(ev.respuesta_ente["numero_registro"])
                      : null;

                  return (
                    <tr key={ev.id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3">
                        <p className="font-mono font-bold text-[#0F294A]">{ev.idempotency_key}</p>
                        <p className="text-[11px] text-slate-500">{ev.tipo_evento}</p>
                      </td>
                      <td className="px-4 py-3">
                        <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-bold text-[#0F294A]">
                          {ev.ente_destino}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        {enviado ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 font-semibold text-emerald-700">
                            <CheckCircle2 className="h-3 w-3" />
                            Sincronizado
                          </span>
                        ) : fallido ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 font-semibold text-rose-700">
                            <AlertTriangle className="h-3 w-3" />
                            Requiere reintento
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 font-semibold text-amber-800">
                            <Clock className="h-3 w-3" />
                            En cola
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono font-semibold text-slate-700">
                        {ev.intentos}
                      </td>
                      <td className="max-w-xs px-4 py-3">
                        {numReg ? (
                          <span className="font-mono font-semibold text-emerald-700">{numReg}</span>
                        ) : ev.ultimo_error ? (
                          <span className="block truncate text-rose-700" title={ev.ultimo_error}>
                            {ev.ultimo_error}
                          </span>
                        ) : (
                          <span className="text-slate-400">Pendiente de entrega</span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-slate-500">
                        {formatearFecha(ev.enviado_en || ev.creado_en)}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {!enviado ? (
                          <button
                            type="button"
                            disabled={reintentandoId === ev.id}
                            onClick={() => handleReintentar(ev.id)}
                            className="inline-flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3 py-1.5 text-[11px] font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
                          >
                            {reintentandoId === ev.id ? (
                              <Loader2 className="h-3 w-3 animate-spin" />
                            ) : (
                              <RefreshCw className="h-3 w-3" />
                            )}
                            Reintentar sincronización
                          </button>
                        ) : (
                          <span className="text-[11px] font-medium text-emerald-700">
                            Sincronizado
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
