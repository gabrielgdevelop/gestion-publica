"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Check,
  CircleAlert,
  Copy,
  ExternalLink,
  FileDown,
  ShieldCheck,
  X,
} from "lucide-react";

const API_PUBLIC_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1";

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
  const [mostrarInfo, setMostrarInfo] = useState(false);
  const botonInfoRef = useRef<HTMLButtonElement>(null);
  const cerrarInfoRef = useRef<HTMLButtonElement>(null);
  const dialogoInfoRef = useRef<HTMLElement>(null);
  const matriz = generarMatrizQr(qrTokenHash || codigoExpediente);
  const rutaVerificacion = `/verificar/${encodeURIComponent(codigoExpediente)}`;

  useEffect(() => {
    if (!mostrarInfo) return;
    const botonInfo = botonInfoRef.current;
    cerrarInfoRef.current?.focus();
    const cerrarConEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMostrarInfo(false);
        return;
      }
      if (event.key !== "Tab") return;

      const elementosEnfocables =
        dialogoInfoRef.current?.querySelectorAll<HTMLElement>(
          "button:not(:disabled), a[href], input:not(:disabled), [tabindex]:not([tabindex='-1'])"
        ) || [];
      const primero = elementosEnfocables[0];
      const ultimo = elementosEnfocables[elementosEnfocables.length - 1];
      if (event.shiftKey && document.activeElement === primero) {
        event.preventDefault();
        ultimo?.focus();
      } else if (!event.shiftKey && document.activeElement === ultimo) {
        event.preventDefault();
        primero?.focus();
      }
    };
    window.addEventListener("keydown", cerrarConEscape);
    return () => {
      window.removeEventListener("keydown", cerrarConEscape);
      botonInfo?.focus();
    };
  }, [mostrarInfo]);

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
    <div className="relative flex w-full min-w-0 flex-col rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
      <div className="flex w-full justify-end">
        <button
          ref={botonInfoRef}
          type="button"
          onClick={() => setMostrarInfo(true)}
          aria-label="Ver información del código QR"
          aria-haspopup="dialog"
          className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-slate-500 transition hover:bg-blue-50 hover:text-[#2563EB] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
        >
          <CircleAlert className="h-4 w-4" />
        </button>
      </div>
      <div className="flex w-full justify-center">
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
      </div>

      <div className="mt-4 w-full min-w-0 text-center">
        <div className="inline-flex max-w-full flex-wrap items-center justify-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-[10px] font-semibold leading-snug text-emerald-700 sm:text-[11px]">
          <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
          <span>Comprobante Digital Verificable</span>
        </div>

        <p
          className="mt-2 whitespace-nowrap font-mono text-xs font-bold tracking-tight text-[#0F294A] sm:text-sm"
          title={codigoExpediente}
        >
          {codigoExpediente}
        </p>
        <p className="mt-1 break-words text-xs font-medium leading-relaxed text-slate-600">
          {institucionSiglas} · {tramiteTitulo}
        </p>
        <p className="mt-1 break-words font-mono text-[10px] leading-relaxed text-slate-400">
          Código único de respaldo:{" "}
          <span className="break-all">{qrTokenHash.slice(0, 16).toUpperCase()}</span>
        </p>
      </div>

      <div className="mt-4 flex w-full min-w-0 flex-col gap-2">
        <Link
          href={rutaVerificacion}
          className="inline-flex w-full min-w-0 items-center justify-center gap-2 rounded-lg bg-[#0F294A] px-3 py-2 text-center text-xs font-semibold leading-snug text-white transition hover:bg-slate-800"
        >
          <ExternalLink className="h-3.5 w-3.5 shrink-0" />
          <span className="break-words">Vista de taquilla</span>
        </Link>
        <a
          href={`${API_PUBLIC_URL}/tramites/verificar/${encodeURIComponent(codigoExpediente)}/pdf/`}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex w-full min-w-0 items-center justify-center gap-2 rounded-lg border border-blue-200 bg-blue-50/70 px-3 py-2 text-center text-xs font-semibold leading-snug text-[#1D4ED8] transition hover:bg-blue-100"
        >
          <FileDown className="h-3.5 w-3.5 shrink-0" />
          <span className="break-words">Descargar PDF oficial</span>
        </a>
        <button
          type="button"
          onClick={handleCopiar}
          className="inline-flex w-full min-w-0 items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-center text-xs font-semibold leading-snug text-slate-700 transition hover:bg-slate-50"
        >
          {copiado ? (
            <>
              <Check className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
              <span className="break-words">Enlace copiado</span>
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5 shrink-0" />
              <span className="break-words">Copiar enlace QR</span>
            </>
          )}
        </button>
      </div>

      {mostrarInfo && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 p-4"
          onClick={() => setMostrarInfo(false)}
        >
          <section
            ref={dialogoInfoRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="qr-info-title"
            className="animate-modal-enter w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-[#2563EB]">
                  Comprobante digital
                </p>
                <h2 id="qr-info-title" className="mt-1 text-lg font-bold text-[#0F294A]">
                  Información de tu código QR
                </h2>
              </div>
              <button
                ref={cerrarInfoRef}
                type="button"
                onClick={() => setMostrarInfo(false)}
                aria-label="Cerrar información del código QR"
                className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-slate-500 transition hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Presenta este código para consultar los datos verificables de tu expediente en
              taquilla. No reemplaza los documentos originales.
            </p>
            <dl className="mt-5 space-y-3 rounded-2xl bg-slate-50 p-4 text-xs">
              <div>
                <dt className="text-slate-500">Número de expediente</dt>
                <dd className="mt-0.5 font-mono font-bold text-[#0F294A]">{codigoExpediente}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Trámite e institución</dt>
                <dd className="mt-0.5 font-semibold text-[#0F294A]">
                  {tramiteTitulo} · {institucionSiglas}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Código único de respaldo</dt>
                <dd className="mt-0.5 break-all font-mono font-semibold text-[#0F294A]">
                  {qrTokenHash.slice(0, 16).toUpperCase()}
                </dd>
              </div>
            </dl>
            <Link
              href={rutaVerificacion}
              onClick={() => setMostrarInfo(false)}
              className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#0F294A] px-4 py-3 text-xs font-semibold text-white transition hover:bg-slate-800"
            >
              <ExternalLink className="h-4 w-4" />
              Ver datos de validación
            </Link>
          </section>
        </div>
      )}
    </div>
  );
}
