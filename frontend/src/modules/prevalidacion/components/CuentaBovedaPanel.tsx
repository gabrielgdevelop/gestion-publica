"use client";

import { useEffect, useState } from "react";
import { Archive, Calendar, CheckCircle2, FileCheck2, Loader2, ShieldCheck } from "lucide-react";
import { apiAuthFetch } from "@/core/api/apiClient";

interface ActivoBoveda {
  id: number;
  documento_uuid: string;
  tipo_recaudo__codigo: string;
  tipo_recaudo__nombre: string;
  institucion_emisora__siglas: string | null;
  nombre_original: string;
  sha256_hash: string;
  fecha_emision: string | null;
  fecha_vencimiento: string | null;
}

export function CuentaBovedaPanel() {
  const [activos, setActivos] = useState<ActivoBoveda[]>([]);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    let activo = true;
    apiAuthFetch<{ activos: ActivoBoveda[] }>("/tramites/boveda/")
      .then((res) => {
        if (activo) setActivos(res.activos || []);
      })
      .catch(() => {})
      .finally(() => {
        if (activo) setCargando(false);
      });
    return () => {
      activo = false;
    };
  }, []);

  return (
    <div className="animate-step-enter space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#0F294A]">Mi Bóveda Digital</h1>
        <p className="mt-1 text-sm text-slate-600">
          Documentos validados y sellados criptográficamente (SHA-256). Se auto-adjuntan en futuros trámites bajo principio de Cero Duplicidad.
        </p>
      </div>

      {cargando ? (
        <div className="flex items-center justify-center gap-2 rounded-3xl border border-slate-200 bg-white py-14 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin text-[#0F294A]" />
          Consultando activos jurídicos en bóveda...
        </div>
      ) : activos.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <Archive className="mx-auto h-9 w-9 text-slate-300" />
          <p className="mt-3 text-sm font-bold text-[#0F294A]">Tu Bóveda aún está vacía</p>
          <p className="mt-1 text-xs text-slate-500">
            Cada documento que un funcionario apruebe en tus trámites se resguardará automáticamente aquí para que nunca tengas que volver a subirlo.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {activos.map((item) => (
            <article
              key={item.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                    <FileCheck2 className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-[#0F294A]">
                      {item.tipo_recaudo__nombre}
                    </p>
                    <p className="truncate text-xs text-slate-500">
                      {item.nombre_original || item.tipo_recaudo__codigo}
                    </p>
                  </div>
                </div>
                <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-bold text-emerald-700">
                  <CheckCircle2 className="h-3 w-3" />
                  Vigente
                </span>
              </div>

              <div className="mt-4 space-y-1.5 rounded-xl bg-slate-50 p-3 text-[11px] text-slate-600">
                {item.institucion_emisora__siglas && (
                  <p>
                    <span className="font-semibold text-slate-500">Ente emisor:</span>{" "}
                    <strong className="font-mono text-[#0F294A]">
                      {item.institucion_emisora__siglas}
                    </strong>
                  </p>
                )}
                <p className="flex items-center gap-1 font-mono text-[10px] text-slate-500">
                  <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-teal-600" />
                  SHA-256: {item.sha256_hash.slice(0, 18).toUpperCase()}...
                </p>
                {item.fecha_vencimiento && (
                  <p className="flex items-center gap-1 text-amber-700">
                    <Calendar className="h-3.5 w-3.5 shrink-0" />
                    Vence: <strong>{item.fecha_vencimiento}</strong>
                  </p>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
