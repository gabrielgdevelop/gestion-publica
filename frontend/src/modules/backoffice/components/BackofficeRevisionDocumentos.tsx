"use client";

import { useState } from "react";
import { CheckCircle2, Download, Eye, FileCheck2, XCircle } from "lucide-react";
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

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <h3 className="text-sm font-bold text-[#0F294A]">Revisión Documental</h3>
      <div className="mt-3 space-y-3">
        {solicitud.documentos.map((doc) => {
          const esInteroperable = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
          const puedeRevisarEste =
            puedeAprobarDocs &&
            !esInteroperable &&
            doc.estado.codigo !== "PENDIENTE" &&
            !solicitud.estado_actual.es_estado_final;

          return (
            <div key={doc.id} className="rounded-xl border border-slate-200 bg-slate-50/40 p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="text-xs font-bold text-[#0F294A]">{doc.requisito_nombre}</p>
                  {doc.nombre_original && (
                    <div className="mt-1 flex flex-wrap items-center gap-2">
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
                    <p className="mt-0.5 break-all font-mono text-[10px] text-slate-400">
                      Código único: {doc.sha256_hash.slice(0, 16).toUpperCase()}
                    </p>
                  )}
                  {doc.observacion_revision && (
                    <p className="mt-1 text-[11px] font-medium text-slate-700">
                      Nota: {doc.observacion_revision}
                    </p>
                  )}
                </div>
                <EstadoBadge codigo={doc.estado.codigo} nombre={doc.estado.nombre} />
              </div>

              {puedeRevisarEste && (
                <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center">
                  <input
                    type="text"
                    value={notasDoc[doc.id] || ""}
                    onChange={(e) => onNotaChange(doc.id, e.target.value)}
                    placeholder="Observación de auditoría (obligatoria si rechazas)"
                    className="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-900"
                  />
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      disabled={procesandoId === doc.id}
                      onClick={() => onRevisarDoc(doc.id, "APROBADO")}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Aprobar
                    </button>
                    <button
                      type="button"
                      disabled={procesandoId === doc.id}
                      onClick={() => onRevisarDoc(doc.id, "RECHAZADO")}
                      className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Observar / Rechazar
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
