"use client";

import { useState } from "react";
import Link from "next/link";
import { Check, Copy, ExternalLink, ShieldCheck } from "lucide-react";

interface QrExpedienteCardProps {
  codigoExpediente: string;
  qrTokenHash: string;
  tramiteTitulo: string;
  institucionSiglas: string;
}

function generarMatrizQr(semilla: string, size = 21): boolean[][] {
  const matriz: boolean[][] = Array.from({ length: size }, () =>
    Array.from({ length: size }, () => false)
  );

  const dibujarFinder = (r0: number, c0: number) => {
    for (let r = 0; r < 7; r++) {
      for (let c = 0; c < 7; c++) {
        const borde = r === 0 || r === 6 || c === 0 || c === 6;
        const centro = r >= 2 && r <= 4 && c >= 2 && c <= 4;
        matriz[r0 + r][c0 + c] = borde || centro;
      }
    }
  };

  dibujarFinder(0, 0);
  dibujarFinder(0, size - 7);
  dibujarFinder(size - 7, 0);

  let hash = 2166136261;
  for (let i = 0; i < semilla.length; i++) {
    hash ^= semilla.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }

  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const enFinder =
        (r < 8 && c < 8) ||
        (r < 8 && c >= size - 8) ||
        (r >= size - 8 && c < 8);
      if (enFinder) continue;

      hash ^= (r * 31 + c * 17) & 0xff;
      hash = Math.imul(hash, 16777619);
      matriz[r][c] = (hash >>> 0) % 2 === 0;
    }
  }
  return matriz;
}

export function QrExpedienteCard({
  codigoExpediente,
  qrTokenHash,
  tramiteTitulo,
  institucionSiglas,
}: QrExpedienteCardProps) {
  const [copiado, setCopiado] = useState(false);
  const matriz = generarMatrizQr(qrTokenHash || codigoExpediente);
  const rutaVerificacion = `/verificar/${encodeURIComponent(codigoExpediente)}`;

  const handleCopiar = async () => {
    const url = `${window.location.origin}${rutaVerificacion}`;
    try {
      await navigator.clipboard.writeText(url);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 1800);
    } catch {
      // fallback silencioso
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start">
        <div className="shrink-0 rounded-xl border border-slate-200 bg-white p-3">
          <svg
            viewBox={`0 0 ${matriz.length} ${matriz.length}`}
            className="h-32 w-32 text-[#0F294A]"
            role="img"
            aria-label={`Código QR del expediente ${codigoExpediente}`}
          >
            {matriz.map((fila, r) =>
              fila.map((activo, c) =>
                activo ? (
                  <rect
                    key={`${r}-${c}`}
                    x={c}
                    y={r}
                    width={1}
                    height={1}
                    fill="currentColor"
                  />
                ) : null
              )
            )}
          </svg>
        </div>

        <div className="flex-1 text-center sm:text-left">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
            <ShieldCheck className="h-3.5 w-3.5" />
            Comprobante Digital Verificable
          </div>

          <p className="mt-2 font-mono text-lg font-bold tracking-tight text-[#0F294A]">
            {codigoExpediente}
          </p>
          <p className="text-xs font-medium text-slate-600">
            {institucionSiglas} · {tramiteTitulo}
          </p>
          <p className="mt-1 font-mono text-[10px] text-slate-400 break-all">
            Código único de respaldo: {qrTokenHash.slice(0, 16).toUpperCase()}
          </p>

          <div className="mt-4 flex flex-wrap justify-center gap-2 sm:justify-start">
            <Link
              href={rutaVerificacion}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-800"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              Vista de taquilla
            </Link>
            <button
              type="button"
              onClick={handleCopiar}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              {copiado ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                  Enlace copiado
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  Copiar enlace QR
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
