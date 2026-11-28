"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, FileDown, Printer, ShieldCheck, XCircle } from "lucide-react";
import { apiFetch } from "@/core/api/apiClient";

const API_PUBLIC_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1";

interface VerificacionQrResponse {
  valido: boolean;
  codigo_expediente: string;
  tramite: string;
  institucion: string;
  institucion_nombre: string;
  estado_codigo: string;
  estado_nombre: string;
  titular_enmascarado: string;
  titular_completo?: string;
  documento_titular?: string;
  prioridad_adulto_mayor?: boolean;
  sello_hmac: string;
  numero_registro_ente?: string;
  emitido_en: string;
}

export function VerificarQrView({ identificador }: { identificador: string }) {
  const [data, setData] = useState<VerificacionQrResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    let activo = true;
    apiFetch<VerificacionQrResponse>(`/tramites/verificar/${encodeURIComponent(identificador)}/`, {
      credentials: "include",
    })
      .then((res) => {
        if (activo) setData(res);
      })
      .catch((err) => {
        if (activo) {
          setError(err instanceof Error ? err.message : "Comprobante no encontrado o inválido.");
        }
      })
      .finally(() => {
        if (activo) setCargando(false);
      });
    return () => {
      activo = false;
    };
  }, [identificador]);

  return (
    <main className="mx-auto max-w-xl px-4 py-8 sm:px-6">
      <div className="mb-4 flex items-center justify-between print:hidden">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-[#0F294A]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Volver al portal
        </Link>
        {data && (
          <div className="flex items-center gap-2">
            <a
              href={`${API_PUBLIC_URL}/tramites/verificar/${encodeURIComponent(data.codigo_expediente)}/pdf/`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-800"
            >
              <FileDown className="h-3.5 w-3.5" />
              Descargar PDF oficial
            </a>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-[#0F294A] hover:bg-slate-50"
            >
              <Printer className="h-3.5 w-3.5" />
              Imprimir
            </button>
          </div>
        )}
      </div>

      {cargando ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Verificando autenticidad del comprobante...
        </div>
      ) : error || !data ? (
        <div className="rounded-xl border border-rose-200 bg-white p-6 text-center">
          <XCircle className="mx-auto h-10 w-10 text-rose-600" />
          <h1 className="mt-3 text-lg font-bold text-[#0F294A]">Comprobante No Válido</h1>
          <p className="mt-1 text-sm text-slate-600">
            {error || "No encontramos ningún expediente asociado a ese código."}
          </p>
        </div>
      ) : (
        <article className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          {/* Marca de agua institucional 4% para impresión oficial */}
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center opacity-[0.04]">
            <Image
              src="/imgs/Coat_of_arms_of_Venezuela.svg"
              alt=""
              width={260}
              height={280}
              aria-hidden="true"
            />
          </div>

          <div className="relative">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-4">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-6 w-6 text-emerald-600" />
                <div>
                  <h1 className="text-base font-bold text-[#0F294A]">Comprobante Oficial Verificado</h1>
                  <p className="text-[11px] font-medium text-slate-500">{data.institucion_nombre}</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
                <ShieldCheck className="h-3.5 w-3.5" />
                Vigente
              </span>
            </div>

            <dl className="mt-4 space-y-3 text-sm">
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Expediente</dt>
                <dd className="font-mono font-bold text-[#0F294A]">{data.codigo_expediente}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Trámite</dt>
                <dd className="text-right font-semibold text-[#0F294A]">{data.tramite}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Estado Actual</dt>
                <dd className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-[#1D4ED8]">
                  {data.estado_nombre}
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Titular</dt>
                <dd className="text-right font-semibold text-[#0F294A]">
                  {data.titular_completo || data.titular_enmascarado}
                  {data.documento_titular && (
                    <span className="ml-1.5 font-mono text-xs font-normal text-slate-500">
                      ({data.documento_titular})
                    </span>
                  )}
                </dd>
              </div>
              {data.prioridad_adulto_mayor && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-800">
                  Atención Prioritaria de Adulto Mayor activada
                </div>
              )}
              {data.numero_registro_ente && (
                <div className="flex justify-between gap-4">
                  <dt className="text-slate-500">Registro Institucional</dt>
                  <dd className="font-mono text-xs font-bold text-emerald-700">{data.numero_registro_ente}</dd>
                </div>
              )}
            </dl>

            <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-3">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-600">
                <ShieldCheck className="h-3.5 w-3.5 text-[#1D4ED8]" />
                Código de respaldo institucional
              </div>
              <p className="mt-1 break-all font-mono text-[10px] text-slate-500">
                {data.sello_hmac.slice(0, 32).toUpperCase()}
              </p>
            </div>
          </div>
        </article>
      )}
    </main>
  );
}
