"use client";

import { useState } from "react";
import { CheckCircle2, Download, Eye, FileCheck2, RotateCcw, XCircle } from "lucide-react";
import { DocumentoVisorModal } from "@/core/ui/DocumentoVisorModal";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { descargarDocumentoSeguro } from "@/modules/prevalidacion/services/expedientes.service";
import type { SolicitudTramite } from "@/modules/prevalidacion/types/expediente.types";

interface BackofficeRevisionDocumentosProps {
  solicitud: SolicitudTramite;
  puedeAprobarDocs: boolean;
  notasDoc: Record<string, string>;
  procesandoId: string | null;
  onNotaChange: (docId: string, nota: string) => void;
  onRevisarDoc: (docId: string, estadoCodigo: "APROBADO" | "RECHAZADO") => void;
  onError: (mensaje: string) => void;
}

const ESTADOS_CONFORMES = new Set([
  "APROBADO",
  "VALIDADO_ENTE",
  "EXONERADO_INTEROPERABILIDAD",
]);

export function BackofficeRevisionDocumentos({
  solicitud,
  puedeAprobarDocs,
  notasDoc,
  procesandoId,
  onNotaChange,
  onRevisarDoc,
  onError,
}: BackofficeRevisionDocumentosProps) {
  const [visorDoc, setVisorDoc] = useState<{
    id: string;
    titulo: string;
    nombre: string;
  } | null>(null);
  const [reevaluandoIds, setReevaluandoIds] = useState<Record<string, boolean>>({});

  const totalDocs = solicitud.documentos.length;
  const conformesCount = solicitud.documentos.filter((d) =>
    ESTADOS_CONFORMES.has(d.estado.codigo)
  ).length;
  const porcentaje = totalDocs > 0 ? Math.round((conformesCount / totalDocs) * 100) : 100;
  const todosConformes = totalDocs > 0 && conformesCount === totalDocs;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-[#0F294A]">
            Revisión Documental de Recaudos
          </h3>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Abre cada archivo en el visor sin salir de esta pantalla y marca si cumple los requisitos.
          </p>
        </div>
        <span
          className={`rounded-full px-3 py-1 text-xs font-bold ${
            todosConformes
              ? "bg-emerald-50 text-emerald-700"
              : "bg-blue-50 text-[#1D4ED8]"
          }`}
        >
          {conformesCount} de {totalDocs} conformes ({porcentaje}%)
        </span>
      </div>

      {/* Barra de progreso documental */}
      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all duration-500 ${
            todosConformes ? "bg-emerald-500" : "bg-[#2563EB]"
          }`}
          style={{ width: `${porcentaje}%` }}
        />
      </div>

      <div className="mt-4 space-y-3">
        {solicitud.documentos.map((doc) => {
          const esInteroperable = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
          const yaAprobado = ESTADOS_CONFORMES.has(doc.estado.codigo);
          const editando = Boolean(reevaluandoIds[doc.id]);
          const puedeRevisarEste =
            puedeAprobarDocs &&
            !esInteroperable &&
            doc.estado.codigo !== "PENDIENTE" &&
            !solicitud.estado_actual.es_estado_final &&
            (!yaAprobado || editando);

          return (
            <div
              key={doc.id}
              className={`rounded-xl border p-4 transition ${
                yaAprobado
                  ? "border-emerald-200 bg-emerald-50/40"
                  : doc.estado.codigo === "RECHAZADO"
                    ? "border-rose-200 bg-rose-50/40"
                    : "border-slate-200 bg-slate-50/60"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-bold text-[#0F294A]">{doc.requisito_nombre}</p>
                  {doc.nombre_original && (
                    <div className="mt-1.5 flex flex-wrap items-center gap-2">
                      <span className="flex items-center gap-1 text-[11px] text-slate-600">
                        <FileCheck2 className="h-3.5 w-3.5 text-blue-600" />
                        {doc.nombre_original}
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          setVisorDoc({
                            id: String(doc.id),
                            titulo: doc.requisito_nombre,
                            nombre: doc.nombre_original,
                          })
                        }
                        className="inline-flex items-center gap-1 rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-[#1D4ED8] transition hover:bg-blue-100"
                      >
                        <Eye className="h-3 w-3" />
                        Ver aquí
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          descargarDocumentoSeguro(String(doc.id), doc.nombre_original).catch(
                            (err: unknown) =>
                              onError(
                                err instanceof Error
                                  ? err.message
                                  : "Error descargando el documento."
                              )
                          )
                        }
                        className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-semibold text-[#0F294A] hover:bg-slate-50"
                      >
                        <Download className="h-3 w-3 text-slate-500" />
                        Descargar
                      </button>
                    </div>
                  )}
                  {doc.sha256_hash && (
                    <p className="mt-1 break-all font-mono text-[10px] text-slate-400">
                      Código único: {doc.sha256_hash.slice(0, 16).toUpperCase()}
                    </p>
                  )}
                  {doc.observacion_revision && (
                    <p className="mt-1.5 text-[11px] font-medium text-slate-700">
                      Observación registrada: {doc.observacion_revision}
                    </p>
                  )}
                </div>

                <div className="flex flex-col items-end gap-1.5">
                  <EstadoBadge codigo={doc.estado.codigo} nombre={doc.estado.nombre} />
                  {yaAprobado &&
                    !esInteroperable &&
                    puedeAprobarDocs &&
                    !solicitud.estado_actual.es_estado_final &&
                    !editando && (
                      <button
                        type="button"
                        onClick={() =>
                          setReevaluandoIds((prev) => ({ ...prev, [doc.id]: true }))
                        }
                        className="inline-flex items-center gap-1 text-[10px] font-semibold text-slate-500 hover:text-[#0F294A]"
                      >
                        <RotateCcw className="h-3 w-3" />
                        Cambiar evaluación
                      </button>
                    )}
                </div>
              </div>

              {puedeRevisarEste && (
                <div className="mt-3 flex flex-col gap-2 border-t border-slate-200/70 pt-3 sm:flex-row sm:items-center">
                  <input
                    type="text"
                    value={notasDoc[doc.id] || ""}
                    onChange={(e) => onNotaChange(doc.id, e.target.value)}
                    placeholder="Nota de revisión (obligatoria si rechazas)"
                    className="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-900"
                  />
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      disabled={procesandoId === doc.id}
                      onClick={() => {
                        setReevaluandoIds((prev) => ({ ...prev, [doc.id]: false }));
                        onRevisarDoc(doc.id, "APROBADO");
                      }}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Aprobar recaudo
                    </button>
                    <button
                      type="button"
                      disabled={procesandoId === doc.id}
                      onClick={() => {
                        setReevaluandoIds((prev) => ({ ...prev, [doc.id]: false }));
                        onRevisarDoc(doc.id, "RECHAZADO");
                      }}
                      className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Rechazar
                    </button>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      <DocumentoVisorModal
        documentoId={visorDoc?.id ?? null}
        titulo={visorDoc?.titulo ?? ""}
        nombreArchivo={visorDoc?.nombre ?? ""}
        onCerrar={() => setVisorDoc(null)}
      />
    </div>
  );
}
