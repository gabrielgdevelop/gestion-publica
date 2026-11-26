"use client";

import { FileSearch, QrCode } from "lucide-react";

interface RastreadorExpedienteBarProps {
  codigoRastreo: string;
  onCodigoChange: (value: string) => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function RastreadorExpedienteBar({
  codigoRastreo,
  onCodigoChange,
  onSubmit,
}: RastreadorExpedienteBarProps) {
  return (
    <div
      className="animate-fade-up mx-auto mt-8 max-w-3xl rounded-2xl border border-slate-200/90 bg-white/90 p-3.5 shadow-xs sm:p-4"
      style={{ animationDelay: "140ms" }}
    >
      <form
        onSubmit={onSubmit}
        className="flex flex-col items-stretch justify-between gap-3 sm:flex-row sm:items-center"
      >
        <div className="flex items-center gap-2.5 text-left">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0F294A]/5 text-[#0F294A]">
            <FileSearch className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-bold text-[#0F294A]">¿Ya iniciaste un trámite?</p>
            <p className="text-[11px] text-slate-500">
              Consulta el estado con tu código de expediente o entra a tu panel personal.
            </p>
          </div>
        </div>

        <div className="flex flex-1 items-center gap-2 sm:max-w-md">
          <label htmlFor="codigo-expediente-rastreo" className="sr-only">
            Código de expediente para rastrear
          </label>
          <input
            id="codigo-expediente-rastreo"
            type="text"
            value={codigoRastreo}
            onChange={(e) => onCodigoChange(e.target.value)}
            placeholder="Ej. EXP-2026-SAIME-A1B2"
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 placeholder:text-slate-400 focus:border-[#2563EB] focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/15"
          />
          <button
            type="submit"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#0F294A] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] focus-visible:ring-offset-2"
          >
            <QrCode className="h-3.5 w-3.5" aria-hidden="true" />
            {codigoRastreo.trim() ? "Rastrear" : "Ver mi panel"}
          </button>
        </div>
      </form>
    </div>
  );
}
