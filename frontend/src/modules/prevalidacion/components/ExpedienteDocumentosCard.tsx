"use client";

import { Download, FileCheck2, FileUp, Loader2 } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { descargarDocumentoSeguro } from "../services/expedientes.service";
import type { SolicitudTramite } from "../types/expediente.types";

interface ExpedienteDocumentosCardProps {
  solicitud: SolicitudTramite;
  subiendoDocId: string | null;
  onSubirReemplazo: (requisitoId: string, archivo: File | undefined) => void;
  onError: (mensaje: string) => void;
}

export function ExpedienteDocumentosCard({
  solicitud,
  subiendoDocId,
  onSubirReemplazo,
  onError,
}: ExpedienteDocumentosCardProps) {
  return (
    <section className="flex h-full flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div>
        <h2 className="text-sm font-bold text-[#0F294A]">Carpeta digital de recaudos</h2>
        <p className="mt-1 text-xs leading-relaxed text-slate-500">
          Aquí puedes revisar el estado de cada documento y subirlo cuando haga falta.
        </p>
      </div>
      {solicitud.documentos.length === 0 ? (
        <p className="mt-5 rounded-xl bg-slate-50 px-4 py-6 text-center text-xs text-slate-500">
          Aún no hay recaudos asociados a este trámite.
        </p>
      ) : (
        <div className="mt-4 flex-1 space-y-2.5">
          {solicitud.documentos.map((doc) => {
            const requiereCarga = ["PENDIENTE", "RECHAZADO", "VENCIDO"].includes(doc.estado.codigo);
            const exonerado = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
            const inputId = `recaudo-${solicitud.id}-${doc.requisito_id}`;
            return (
              <div
                key={doc.id}
                className={`rounded-xl border p-3.5 ${
                  doc.estado.codigo === "RECHAZADO"
                    ? "border-rose-200 bg-rose-50/40"
                    : exonerado
                      ? "border-emerald-200 bg-emerald-50/30"
                      : "border-slate-200 bg-slate-50/40"
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-bold text-[#0F294A]">{doc.requisito_nombre}</p>
                    {doc.nombre_original && (
                      <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-500">
                        <FileCheck2 className="h-3.5 w-3.5 text-blue-600" />
                        {doc.nombre_original} · Código único:{" "}
                        {doc.sha256_hash.slice(0, 10).toUpperCase()}
                      </p>
                    )}
                    {doc.observacion_revision && (
                      <p className="mt-1 text-[11px] font-medium text-slate-700">
                        {doc.observacion_revision}
                      </p>
                    )}
                  </div>
                  <EstadoBadge codigo={doc.estado.codigo} nombre={doc.estado.nombre} />
                </div>

                <div className="mt-3 flex flex-wrap items-center gap-2">
                  {doc.nombre_original && (
                    <button
                      type="button"
                      onClick={() =>
                        descargarDocumentoSeguro(doc.id, doc.nombre_original).catch((err: unknown) =>
                          onError(
                            err instanceof Error ? err.message : "Error al descargar el documento."
                          )
                        )
                      }
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
                    >
                      <Download className="h-3.5 w-3.5 text-[#2563EB]" />
                      Descargar documento
                    </button>
                  )}

                  {requiereCarga && !solicitud.estado_actual.es_estado_final && (
                    <label
                      htmlFor={inputId}
                      className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[#2563EB] px-3 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 focus-within:outline-none focus-within:ring-2 focus-within:ring-blue-500 focus-within:ring-offset-2 ${
                        subiendoDocId === doc.requisito_id ? "pointer-events-none opacity-60" : ""
                      }`}
                    >
                      {subiendoDocId === doc.requisito_id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <FileUp className="h-3.5 w-3.5" />
                      )}
                      {subiendoDocId === doc.requisito_id
                        ? "Subiendo documento..."
                        : doc.estado.codigo === "RECHAZADO"
                          ? "Subir documento corregido"
                          : "Subir documento"}
                      <input
                        id={inputId}
                        type="file"
                        accept=".pdf,.jpg,.jpeg,.png"
                        disabled={subiendoDocId === doc.requisito_id}
                        className="sr-only"
                        onChange={(e) => {
                          onSubirReemplazo(doc.requisito_id, e.currentTarget.files?.[0]);
                          e.currentTarget.value = "";
                        }}
                      />
                    </label>
                  )}
                </div>
                {requiereCarga && !solicitud.estado_actual.es_estado_final && (
                  <p className="mt-2 text-[10px] text-slate-400">
                    Formatos: {doc.formatos_permitidos} · Máximo {doc.tamano_max_mb} MB
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
