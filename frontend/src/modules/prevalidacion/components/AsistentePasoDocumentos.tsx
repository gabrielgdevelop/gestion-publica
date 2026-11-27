"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, FileCheck2, FileUp, Loader2, UploadCloud } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import type { SolicitudTramite } from "../types/expediente.types";
import { PagoMovilCasheaCard } from "./PagoMovilCasheaCard";

interface AsistentePasoDocumentosProps {
  solicitud: SolicitudTramite;
  subiendoDocId: string | null;
  montoUsd?: number;
  cedulaUsuario?: string;
  telefonoUsuario?: string;
  onSubirArchivo: (requisitoId: string, archivo: File | undefined) => void;
  onPagoConciliado?: () => void;
}

export function AsistentePasoDocumentos({
  solicitud,
  subiendoDocId,
  montoUsd = 0,
  cedulaUsuario = "",
  telefonoUsuario = "",
  onSubirArchivo,
  onPagoConciliado,
}: AsistentePasoDocumentosProps) {
  const todosValidados =
    solicitud.documentos.length > 0 &&
    solicitud.documentos.every((d) => d.estado.codigo === "EXONERADO_INTEROPERABILIDAD");

  return (
    <div className="animate-step-enter mt-6 grid items-stretch gap-6 lg:grid-cols-5">
      {/* Izquierda: Comprobante QR ocupando altura completa */}
      <aside className="flex min-w-0 flex-col justify-between gap-4 rounded-3xl border border-slate-200/80 bg-white p-5 shadow-xs lg:col-span-2">
        <QrExpedienteCard
          codigoExpediente={solicitud.codigo_expediente}
          qrTokenHash={solicitud.qr_token_hash}
          tramiteTitulo={solicitud.tramite_titulo}
          institucionSiglas={solicitud.institucion}
        />

        <div className="rounded-2xl bg-[#F8FAFC] p-4">
          <h3 className="text-sm font-bold text-[#0F294A]">¿Qué sigue ahora?</h3>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            {todosValidados
              ? "Tus requisitos ya fueron validados por el ente. Entra a tu panel para agendar tu cita presencial."
              : "Al subir los documentos pendientes, tu expediente pasa a revisión y podrás seguir cada estado desde tu panel."}
          </p>
          <Link
            href={`/mi-panel?expediente=${solicitud.id}`}
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#2563EB] px-4 py-3 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.26)] transition hover:bg-blue-700"
          >
            Ir a Mi Panel y seguir mi trámite
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </aside>

      {/* Derecha: Carpeta Digital de Recaudos + Pago Móvil BNC si aplica arancel */}
      <div className="flex min-w-0 flex-col gap-5 lg:col-span-3">
        {montoUsd > 0 && (
          <PagoMovilCasheaCard
            solicitudId={String(solicitud.id)}
            montoUsd={montoUsd}
            cedulaDefault={cedulaUsuario}
            telefonoDefault={telefonoUsuario}
            onConciliado={onPagoConciliado}
          />
        )}
        <div className="flex h-full flex-col rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs">
          <h2 className="text-base font-bold text-[#0F294A]">Carpeta Digital de Recaudos</h2>
          <p className="mt-1 text-xs text-slate-500">
            Se creará un código único para cada documento que subas, manteniéndolo protegido durante todo el trámite.
          </p>

          {todosValidados && (
            <div className="mt-4 flex items-start gap-2.5 rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-emerald-800">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <div>
                <p className="font-bold">No necesitas subir ningún archivo para este caso</p>
                <p className="mt-0.5 text-emerald-700">
                  Todos los recaudos aplicables ya fueron verificados automáticamente con la institución.
                </p>
              </div>
            </div>
          )}

          <div className="mt-5 flex-1 space-y-3.5">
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
                      ? "border-emerald-200/80 bg-emerald-50/35"
                      : "border-slate-200 bg-[#F8FAFC]"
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
                    <p className="mt-2.5 flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                      <CheckCircle2 className="h-4 w-4 shrink-0" />
                      {doc.observacion_revision || "Validado automáticamente por el ente."}
                    </p>
                  ) : (
                    <div className="mt-3 space-y-2.5">
                      {cargadoOAprobado && (
                        <div className="flex items-center gap-2 rounded-xl bg-blue-50/80 px-3 py-2 text-xs font-medium text-[#0F294A]">
                          <FileCheck2 className="h-4 w-4 shrink-0 text-[#2563EB]" />
                          <span className="truncate">{doc.nombre_original}</span>
                          <span className="ml-auto shrink-0 font-mono text-[10px] text-[#2563EB]">
                            {doc.sha256_hash.slice(0, 10).toUpperCase()}
                          </span>
                        </div>
                      )}

                      <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-[#2563EB]/35 bg-white px-4 py-3 text-xs font-semibold text-[#2563EB] transition hover:border-[#2563EB] hover:bg-blue-50/40">
                        {subiendoDocId === doc.requisito_id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : cargadoOAprobado ? (
                          <FileUp className="h-4 w-4" />
                        ) : (
                          <UploadCloud className="h-4 w-4" />
                        )}
                        {cargadoOAprobado
                          ? "Reemplazar archivo adjunto"
                          : "Haz clic aquí para subir tu documento"}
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
    </div>
  );
}
