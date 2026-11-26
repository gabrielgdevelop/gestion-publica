"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  Building2,
  Calendar,
  CheckCircle2,
  Loader2,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { verificarQrPublico } from "../services/expedientes.service";
import type { VerificacionQrPublica } from "../types/expediente.types";

interface VerificarQrViewProps {
  identificador: string;
}

export function VerificarQrView({ identificador }: VerificarQrViewProps) {
  const [datos, setDatos] = useState<VerificacionQrPublica | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCargando(true);
    verificarQrPublico(identificador)
      .then(setDatos)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Comprobante no encontrado.");
      })
      .finally(() => setCargando(false));
  }, [identificador]);

  if (cargando) {
    return (
      <div className="flex items-center justify-center gap-2 py-24 text-sm text-slate-500">
        <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
        Verificando autenticidad del comprobante QR...
      </div>
    );
  }

  if (!datos || error) {
    return (
      <main className="mx-auto max-w-xl px-4 py-20 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-red-50 text-red-600">
          <AlertCircle className="h-6 w-6" />
        </div>
        <h1 className="mt-4 text-xl font-bold text-[#0F294A]">Comprobante inválido o inexistente</h1>
        <p className="mt-1 text-sm text-slate-500">{error}</p>
        <Link
          href="/"
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2.5 text-xs font-semibold text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Ir al portal principal
        </Link>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <div className="rounded-3xl border border-emerald-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-5">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <div>
              <span className="block text-xs font-bold uppercase tracking-wider text-emerald-700">
                Expediente Verificado · Taquilla Pública
              </span>
              <h1 className="font-mono text-xl font-bold text-[#0F294A]">
                {datos.codigo_expediente}
              </h1>
            </div>
          </div>

          <EstadoBadge
            codigo={datos.estado_actual.codigo}
            nombre={datos.estado_actual.nombre}
            colorUi={datos.estado_actual.color_ui}
          />
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-2xl bg-slate-50 p-4">
            <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
              <UserCheck className="h-3.5 w-3.5" />
              Titular / Solicitante
            </span>
            <p className="mt-1 text-sm font-bold text-[#0F294A]">{datos.solicitante_nombre}</p>
            <p className="font-mono text-xs text-slate-600">{datos.solicitante_documento}</p>
          </div>

          <div className="rounded-2xl bg-slate-50 p-4">
            <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
              <Building2 className="h-3.5 w-3.5" />
              Trámite y Entidad Competente
            </span>
            <p className="mt-1 text-sm font-bold text-[#0F294A]">{datos.tramite}</p>
            <p className="text-xs text-slate-600">
              {datos.institucion} · {datos.tipo_entidad} · Reglas {datos.version_reglas}
            </p>
          </div>
        </div>

        {datos.cita_taquilla && (
          <div className="mt-4 rounded-2xl border border-blue-200 bg-blue-50/60 p-4 text-xs text-[#0F294A]">
            <p className="flex items-center gap-1.5 font-bold">
              <Calendar className="h-4 w-4 text-[#2563EB]" />
              Cita presencial asignada: {datos.cita_taquilla.sede.nombre}
            </p>
            <p className="mt-1 text-slate-600">
              {datos.cita_taquilla.fecha} · {datos.cita_taquilla.bloque_horario} · Estado:{" "}
              <strong>{datos.cita_taquilla.estado_cita}</strong>
            </p>
          </div>
        )}

        <div className="mt-6">
          <h2 className="text-sm font-bold text-[#0F294A]">Resumen de Recaudos e Integridad</h2>
          <div className="mt-3 space-y-2">
            {datos.documentos.map((doc, idx) => (
              <div
                key={idx}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 px-3.5 py-2.5"
              >
                <div>
                  <p className="text-xs font-semibold text-[#0F294A]">{doc.requisito}</p>
                  {doc.sha256_hash && (
                    <p className="font-mono text-[10px] text-slate-400">
                      Código único: {doc.sha256_hash.slice(0, 16).toUpperCase()}
                    </p>
                  )}
                  {doc.exonerado && (
                    <p className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700">
                      <CheckCircle2 className="h-3 w-3" />
                      Exonerado vía interoperabilidad estatal
                    </p>
                  )}
                </div>
                <EstadoBadge codigo={doc.estado} nombre={doc.estado_nombre} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}
