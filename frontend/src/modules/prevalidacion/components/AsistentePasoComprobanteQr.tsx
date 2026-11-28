"use client";

import Link from "next/link";
import { ArrowLeft, ArrowRight, CheckCircle2, CreditCard, FileCheck2 } from "lucide-react";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import type { SolicitudTramite } from "../types/expediente.types";

interface AsistentePasoComprobanteQrProps {
  solicitud: SolicitudTramite;
  montoUsd: number;
  onVolverDocumentos: () => void;
}

export function AsistentePasoComprobanteQr({
  solicitud,
  montoUsd,
  onVolverDocumentos,
}: AsistentePasoComprobanteQrProps) {
  const totalDocs = solicitud.documentos.length;
  const docsListos = solicitud.documentos.filter((d) =>
    ["EXONERADO_INTEROPERABILIDAD", "CARGADO", "APROBADO", "EN_REVISION"].includes(d.estado.codigo)
  ).length;
  const estadoPago = solicitud.pago_movil?.estado_orden;

  return (
    <div className="animate-step-enter mt-6 grid items-start gap-6 lg:grid-cols-12">
      {/* Comprobante QR con espacio limpio */}
      <div className="lg:col-span-5">
        <QrExpedienteCard
          codigoExpediente={solicitud.codigo_expediente}
          qrTokenHash={solicitud.qr_token_hash}
          tramiteTitulo={solicitud.tramite_titulo}
          institucionSiglas={solicitud.institucion}
        />
      </div>

      {/* Resumen final y acceso directo a Mis trámites */}
      <div className="space-y-5 rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs lg:col-span-7 sm:p-7">
        <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          Comprobante de expediente emitido
        </div>

        <div>
          <h2 className="text-xl font-bold text-[#0F294A]">
            Tu expediente <span className="font-mono">{solicitud.codigo_expediente}</span> está registrado
          </h2>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
            Guarda o descarga tu comprobante QR. Desde <strong>Mis trámites</strong> podrás hacer
            seguimiento en tiempo real, subir o reemplazar recaudos y agendar tu cita cuando corresponda.
          </p>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4">
            <div className="flex items-center gap-2 text-xs font-bold text-[#0F294A]">
              <FileCheck2 className="h-4 w-4 text-[#2563EB]" />
              Recaudos digitales
            </div>
            <p className="mt-1.5 text-xs text-slate-600">
              <strong>{docsListos}</strong> de <strong>{totalDocs}</strong> recaudos listos o validados
              por interoperabilidad.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4">
            <div className="flex items-center gap-2 text-xs font-bold text-[#0F294A]">
              <CreditCard className="h-4 w-4 text-[#2563EB]" />
              Estado de arancel
            </div>
            <p className="mt-1.5 text-xs text-slate-600">
              {montoUsd <= 0
                ? "Trámite gratuito sin pago requerido."
                : estadoPago === "CONCILIADA"
                  ? "Pago Móvil verificado por la institución."
                  : estadoPago === "REPORTADA"
                    ? "Pago Móvil reportado · pendiente de verificación por funcionario."
                    : "Pendiente de reportar Pago Móvil (puedes hacerlo también desde Mis trámites)."}
            </p>
          </div>
        </div>

        <div className="flex flex-col-reverse gap-3 border-t border-slate-100 pt-5 sm:flex-row sm:items-center sm:justify-between">
          <button
            type="button"
            onClick={onVolverDocumentos}
            className="inline-flex items-center justify-center gap-1.5 rounded-full border border-slate-200 bg-white px-5 py-3 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver a recaudos y pago
          </button>
          <Link
            href="/mi-panel?seccion=tramites"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-[#2563EB] px-6 py-3 text-xs font-semibold text-white shadow-[0_6px_18px_rgba(37,99,235,0.28)] transition hover:bg-blue-700"
          >
            Ir a Mis trámites
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </div>
  );
}
