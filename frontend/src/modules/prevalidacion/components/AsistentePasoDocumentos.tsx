"use client";

import { ArrowRight, CheckCircle2, FileCheck2, FileUp, Loader2, UploadCloud } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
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
  onContinuarQr: () => void;
}

export function AsistentePasoDocumentos({
  solicitud,
  subiendoDocId,
  montoUsd = 0,
  cedulaUsuario = "",
  telefonoUsuario = "",
  onSubirArchivo,
  onPagoConciliado,
  onContinuarQr,
}: AsistentePasoDocumentosProps) {
  const todosValidados =
    solicitud.documentos.length > 0 &&
    solicitud.documentos.every((d) => d.estado.codigo === "EXONERADO_INTEROPERABILIDAD");

  return (
    <div className="animate-step-enter mt-6 space-y-6">
      {/* 1. Carpeta Digital de Recaudos (ancho completo y respirable) */}
      <section className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-7">
        <h2 className="text-base font-bold text-[#0F294A]">Carpeta Digital de Recaudos</h2>
        <p className="mt-1 text-xs text-slate-500">
          Adjunta tus documentos en PDF o imagen antes de emitir tu comprobante QR. Cada archivo queda protegido con un código único verificable.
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

        <div className="mt-5 grid gap-3.5 md:grid-cols-2">
          {solicitud.documentos.map((doc) => {
            const exonerado = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
            const cargadoOAprobado = ["CARGADO", "APROBADO", "EN_REVISION"].includes(
              doc.estado.codigo
            );

            return (
              <div
                key={doc.id}
                className={`flex flex-col justify-between rounded-2xl border p-4 ${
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
                  <p className="mt-3 flex items-center gap-1.5 text-xs font-medium text-emerald-700">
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
                        onChange={(e) => {
                          onSubirArchivo(doc.requisito_id, e.target.files?.[0]);
                          e.currentTarget.value = "";
                        }}
                      />
                    </label>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* 2. Pago Móvil BNC (proceso previo al comprobante QR si el trámite tiene arancel) */}
      {montoUsd > 0 && (
        <PagoMovilCasheaCard
          solicitudId={String(solicitud.id)}
          montoUsd={montoUsd}
          cedulaDefault={cedulaUsuario}
          telefonoDefault={telefonoUsuario}
          motivoRechazoPrevio={solicitud.pago_movil?.motivo_rechazo || ""}
          onConciliado={onPagoConciliado}
        />
      )}

      {/* Acción para avanzar al paso final del Comprobante QR */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-3xl border border-slate-200/80 bg-white p-5 shadow-xs">
        <p className="text-xs leading-relaxed text-slate-600">
          {montoUsd > 0
            ? "Cuando hayas cargado tus recaudos y reportado tu Pago Móvil, continúa para ver y descargar tu comprobante QR."
            : "Cuando hayas cargado tus documentos, continúa para ver y descargar tu comprobante QR."}
        </p>
        <button
          type="button"
          onClick={onContinuarQr}
          className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#2563EB] px-6 py-3.5 text-xs font-bold text-white shadow-[0_6px_18px_rgba(37,99,235,0.26)] transition hover:bg-blue-700 sm:w-auto"
        >
          Continuar al comprobante QR
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
