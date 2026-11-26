"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, FileCheck2, FileUp, Loader2 } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import type { SolicitudTramite } from "../types/expediente.types";

interface AsistentePasoDocumentosProps {
  solicitud: SolicitudTramite;
  subiendoDocId: string | null;
  onSubirArchivo: (requisitoId: string, archivo: File | undefined) => void;
}

export function AsistentePasoDocumentos({
  solicitud,
  subiendoDocId,
  onSubirArchivo,
}: AsistentePasoDocumentosProps) {
  return (
    <div className="animate-step-enter mt-6 grid gap-6 lg:grid-cols-5">
      <div className="space-y-4 lg:col-span-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-bold text-[#0F294A]">Carpeta Digital de Recaudos</h2>
          <p className="mt-1 text-xs text-slate-500">
            Se creará un código único para cada documento que subas, manteniéndolo protegido durante todo el trámite.
          </p>

          <div className="mt-5 space-y-3">
            {solicitud.documentos.map((doc) => {
              const exonerado = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
              const cargadoOAprobado = ["CARGADO", "APROBADO", "EN_REVISION"].includes(
                doc.estado.codigo
              );

              return (
                <div
                  key={doc.id}
                  className={`rounded-2xl border p-4 ${
                    exonerado
                      ? "border-emerald-200 bg-emerald-50/40"
                      : "border-slate-200 bg-slate-50/40"
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-bold text-[#0F294A]">{doc.requisito_nombre}</p>
                      <p className="text-[11px] text-slate-500">
                        Formatos: {doc.formatos_permitidos} · Máx. {doc.tamano_max_mb} MB
                      </p>
                    </div>
                    <EstadoBadge codigo={doc.estado.codigo} nombre={doc.estado.nombre} />
                  </div>

                  {exonerado ? (
                    <p className="mt-2 flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                      <CheckCircle2 className="h-4 w-4" />
                      {doc.observacion_revision || "Validado automáticamente por el ente."}
                    </p>
                  ) : (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                      <div className="text-xs text-slate-600">
                        {cargadoOAprobado ? (
                          <span className="inline-flex items-center gap-1.5 font-medium text-blue-700">
                            <FileCheck2 className="h-4 w-4" />
                            {doc.nombre_original} · Código único:{" "}
                            {doc.sha256_hash.slice(0, 10).toUpperCase()}
                          </span>
                        ) : (
                          <span>Adjunta el archivo digital correspondiente.</span>
                        )}
                      </div>

                      <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-blue-700">
                        {subiendoDocId === doc.requisito_id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <FileUp className="h-3.5 w-3.5" />
                        )}
                        {cargadoOAprobado ? "Reemplazar archivo" : "Subir archivo"}
                        <input
                          type="file"
                          accept=".pdf,.jpg,.jpeg,.png"
                          className="hidden"
                          disabled={subiendoDocId === doc.requisito_id}
                          onChange={(e) => onSubirArchivo(doc.requisito_id, e.target.files?.[0])}
                        />
                      </label>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <aside className="space-y-4 lg:col-span-2">
        <QrExpedienteCard
          codigoExpediente={solicitud.codigo_expediente}
          qrTokenHash={solicitud.qr_token_hash}
          tramiteTitulo={solicitud.tramite_titulo}
          institucionSiglas={solicitud.institucion}
        />

        <div className="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 className="text-sm font-bold text-[#0F294A]">¿Qué sigue ahora?</h3>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            Al completar los recaudos faltantes, tu expediente pasa automáticamente a{" "}
            <strong>En revisión documental</strong>. Desde <strong>Mi Panel</strong> podrás seguir cada estado en tiempo real y agendar tu cita presencial cuando sea pre-validado.
          </p>
          <Link
            href={`/mi-panel?expediente=${solicitud.id}`}
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800"
          >
            Abrir en Mi Panel y ver estados
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </aside>
    </div>
  );
}
