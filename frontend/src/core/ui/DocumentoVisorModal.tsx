"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  Download,
  FileText,
  Loader2,
  RotateCw,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { useLockBodyScroll } from "@/core/hooks/useLockBodyScroll";
import { obtenerBlobDocumentoSeguro } from "@/modules/prevalidacion/services/expedientes.service";

interface DocumentoVisorModalProps {
  documentoId: string | null;
  urlPersonalizada?: string | null;
  titulo: string;
  nombreArchivo: string;
  onCerrar: () => void;
}

export function DocumentoVisorModal({
  documentoId,
  urlPersonalizada = null,
  titulo,
  nombreArchivo,
  onCerrar,
}: DocumentoVisorModalProps) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [contentType, setContentType] = useState<string>("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [rotacion, setRotacion] = useState(0);

  const abierto = Boolean(documentoId || urlPersonalizada);
  useLockBodyScroll(abierto);

  useEffect(() => {
    if (!abierto) return;
    let activo = true;
    let urlLocal: string | null = null;

    setCargando(true);
    setError(null);
    setBlobUrl(null);
    setZoom(1);
    setRotacion(0);

    const cargar = async (): Promise<{ blob: Blob; contentType: string }> => {
      if (urlPersonalizada) {
        const res = await fetch(urlPersonalizada, { credentials: "include" });
        if (!res.ok) {
          throw new Error("No se pudo cargar el comprobante de forma segura.");
        }
        const blob = await res.blob();
        return {
          blob,
          contentType: res.headers.get("content-type") || blob.type || "image/png",
        };
      }
      return obtenerBlobDocumentoSeguro(documentoId as string);
    };

    cargar()
      .then(({ blob, contentType: mime }) => {
        if (!activo) return;
        urlLocal = window.URL.createObjectURL(blob);
        setBlobUrl(urlLocal);
        setContentType(mime.toLowerCase());
      })
      .catch((err: unknown) => {
        if (!activo) return;
        setError(err instanceof Error ? err.message : "No se pudo cargar el documento.");
      })
      .finally(() => {
        if (activo) setCargando(false);
      });

    return () => {
      activo = false;
      if (urlLocal) window.URL.revokeObjectURL(urlLocal);
    };
  }, [abierto, documentoId, urlPersonalizada]);

  useEffect(() => {
    if (!abierto) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCerrar();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [abierto, onCerrar]);

  if (!abierto) return null;

  const nombreLower = (nombreArchivo || "").toLowerCase();
  const esImagen =
    contentType.startsWith("image/") || /\.(png|jpe?g|webp|gif)$/i.test(nombreLower);
  const esPdf = contentType.includes("pdf") || nombreLower.endsWith(".pdf");

  const handleDescargar = () => {
    if (!blobUrl) return;
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = nombreArchivo || "documento";
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex touch-none overscroll-none items-center justify-center bg-slate-950/70 p-3 backdrop-blur-xs sm:p-5"
      onClick={onCerrar}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="visor-doc-title"
        className="animate-modal-enter flex max-h-[92dvh] w-full max-w-4xl flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 px-5 py-3.5">
          <div className="min-w-0">
            <h2 id="visor-doc-title" className="truncate text-sm font-bold text-[#0F294A]">
              {titulo}
            </h2>
            <p className="truncate text-xs text-slate-500">{nombreArchivo}</p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {esImagen && blobUrl && (
              <>
                <button
                  type="button"
                  onClick={() => setZoom((z) => Math.max(0.5, Number((z - 0.25).toFixed(2))))}
                  title="Alejar"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
                >
                  <ZoomOut className="h-4 w-4" />
                </button>
                <span className="px-1.5 font-mono text-xs font-semibold text-slate-600">
                  {Math.round(zoom * 100)}%
                </span>
                <button
                  type="button"
                  onClick={() => setZoom((z) => Math.min(3, Number((z + 0.25).toFixed(2))))}
                  title="Acercar"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
                >
                  <ZoomIn className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => setRotacion((r) => (r + 90) % 360)}
                  title="Rotar 90°"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100"
                >
                  <RotateCw className="h-4 w-4" />
                </button>
              </>
            )}

            {blobUrl && (
              <button
                type="button"
                onClick={handleDescargar}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-800"
              >
                <Download className="h-3.5 w-3.5" />
                Descargar
              </button>
            )}

            <button
              type="button"
              onClick={onCerrar}
              aria-label="Cerrar visor"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </header>

        <div className="flex min-h-[55vh] flex-1 items-center justify-center overflow-auto bg-slate-900/5 p-4">
          {cargando ? (
            <div className="flex flex-col items-center gap-2 text-sm text-slate-500">
              <Loader2 className="h-6 w-6 animate-spin text-[#2563EB]" />
              Cargando vista previa segura...
            </div>
          ) : error ? (
            <div className="flex max-w-sm flex-col items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 p-6 text-center text-xs font-medium text-rose-700">
              <AlertCircle className="h-6 w-6 text-rose-600" />
              {error}
            </div>
          ) : blobUrl && esImagen ? (
            <div className="flex items-center justify-center overflow-auto p-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={blobUrl}
                alt={titulo}
                style={{
                  transform: `scale(${zoom}) rotate(${rotacion}deg)`,
                  transformOrigin: "center center",
                }}
                className="max-h-[70vh] max-w-full rounded-xl border border-slate-200 bg-white object-contain shadow-md transition-transform duration-150"
              />
            </div>
          ) : blobUrl && esPdf ? (
            <iframe
              src={blobUrl}
              title={titulo}
              className="h-[72vh] w-full rounded-xl border border-slate-200 bg-white"
            />
          ) : (
            <div className="flex flex-col items-center gap-3 rounded-2xl border border-slate-200 bg-white p-8 text-center">
              <FileText className="h-10 w-10 text-[#2563EB]" />
              <p className="text-sm font-bold text-[#0F294A]">{nombreArchivo}</p>
              <p className="text-xs text-slate-500">
                Este tipo de archivo no soporta vista previa directa. Puedes descargarlo para revisarlo.
              </p>
              {blobUrl && (
                <button
                  type="button"
                  onClick={handleDescargar}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                >
                  <Download className="h-3.5 w-3.5" />
                  Descargar archivo
                </button>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
