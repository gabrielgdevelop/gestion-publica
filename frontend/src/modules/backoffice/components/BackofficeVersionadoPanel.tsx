"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import type { TramiteResumen } from "@/modules/catalogo/types/catalogo.types";
import { versionarTramiteBackoffice } from "../services/backoffice.service";

interface BackofficeVersionadoPanelProps {
  tramitesEditables: TramiteResumen[];
  onVersionadoExitoso: (mensaje: string) => Promise<void>;
  onError: (mensaje: string) => void;
}

export function BackofficeVersionadoPanel({
  tramitesEditables,
  onVersionadoExitoso,
  onError,
}: BackofficeVersionadoPanelProps) {
  const [tramiteEditar, setTramiteEditar] = useState<TramiteResumen | null>(null);
  const [formTiempo, setFormTiempo] = useState("");
  const [formCosto, setFormCosto] = useState("");
  const [formDesc, setFormDesc] = useState("");
  const [versionando, setVersionando] = useState(false);

  const handleSeleccionar = (t: TramiteResumen) => {
    setTramiteEditar(t);
    setFormTiempo(t.tiempo_estimado || "");
    setFormCosto(t.costo_base || "");
    setFormDesc(t.descripcionCorta || "");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tramiteEditar) return;
    setVersionando(true);
    try {
      const actualizado = await versionarTramiteBackoffice(tramiteEditar.slug, {
        tiempo_estimado: formTiempo,
        costo_base: formCosto,
        descripcion_corta: formDesc,
      });
      await onVersionadoExitoso(
        `Trámite '${actualizado.titulo}' actualizado a la versión ${actualizado.version}.`
      );
      setTramiteEditar(null);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No se pudo versionar el trámite.");
    } finally {
      setVersionando(false);
    }
  };

  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-12">
      <div className="space-y-3 lg:col-span-6">
        {tramitesEditables.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => handleSeleccionar(t)}
            className={`w-full rounded-2xl border p-4 text-left transition ${
              tramiteEditar?.id === t.id
                ? "border-[#2563EB] bg-blue-50/40"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#2563EB]">{t.institucion.siglas}</span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-bold text-[#0F294A]">
                {t.version}
              </span>
            </div>
            <p className="mt-1 text-sm font-bold text-[#0F294A]">{t.titulo}</p>
            <p className="mt-0.5 text-xs text-slate-500">
              {t.tiempo_estimado} · {t.costo_base}
            </p>
          </button>
        ))}
      </div>

      <div className="lg:col-span-6">
        {tramiteEditar ? (
          <form
            onSubmit={handleSubmit}
            className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs"
          >
            <h2 className="text-base font-bold text-[#0F294A]">
              Publicar nueva versión de «{tramiteEditar.titulo}»
            </h2>
            <p className="text-xs text-slate-500">
              Versión actual: <strong className="font-mono">{tramiteEditar.version}</strong>. Al guardar se incrementará automáticamente y quedará registrada en auditoría.
            </p>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Tiempo estimado</label>
              <input
                type="text"
                value={formTiempo}
                onChange={(e) => setFormTiempo(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Costo base</label>
              <input
                type="text"
                value={formCosto}
                onChange={(e) => setFormCosto(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Descripción ciudadana
              </label>
              <textarea
                rows={3}
                value={formDesc}
                onChange={(e) => setFormDesc(e.target.value)}
                className="mt-1 min-h-[88px] max-h-[220px] w-full resize-y rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900"
              />
            </div>

            <button
              type="submit"
              disabled={versionando}
              className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
            >
              {versionando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Publicar nueva versión
            </button>
          </form>
        ) : (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
            Selecciona un trámite de la lista para actualizar su ficha técnica y generar una nueva versión.
          </div>
        )}
      </div>
    </div>
  );
}
