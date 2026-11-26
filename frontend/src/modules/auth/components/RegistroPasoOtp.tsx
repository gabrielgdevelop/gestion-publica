"use client";

import type { MutableRefObject } from "react";
import { ArrowLeft, Loader2, RefreshCw } from "lucide-react";

interface RegistroPasoOtpProps {
  email: string;
  digitos: string[];
  inputsRef: MutableRefObject<(HTMLInputElement | null)[]>;
  avisoReenvio: string | null;
  enviando: boolean;
  onCambioDigito: (index: number, value: string) => void;
  onPegarCodigo: (e: React.ClipboardEvent) => void;
  onReenviar: () => void;
  onVolver: () => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function RegistroPasoOtp({
  email,
  digitos,
  inputsRef,
  avisoReenvio,
  enviando,
  onCambioDigito,
  onPegarCodigo,
  onReenviar,
  onVolver,
  onSubmit,
}: RegistroPasoOtpProps) {
  return (
    <form onSubmit={onSubmit} className="animate-step-enter space-y-5">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Confirma tu correo</h2>
        <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
          Ingresa el código de 6 dígitos que enviamos a{" "}
          <span className="font-semibold text-[#0F294A]">{email}</span>
        </p>
      </div>

      {avisoReenvio && (
        <p className="rounded-xl bg-emerald-50 px-3.5 py-2 text-xs font-medium text-emerald-700">
          {avisoReenvio}
        </p>
      )}

      <div className="grid grid-cols-6 gap-1.5 sm:gap-2" onPaste={onPegarCodigo}>
        {digitos.map((d, idx) => (
          <input
            key={idx}
            ref={(el) => {
              inputsRef.current[idx] = el;
            }}
            type="text"
            inputMode="numeric"
            autoComplete={idx === 0 ? "one-time-code" : "off"}
            maxLength={1}
            aria-label={`Dígito ${idx + 1} del código`}
            value={d}
            onChange={(e) => onCambioDigito(idx, e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Backspace" && !digitos[idx] && idx > 0) {
                inputsRef.current[idx - 1]?.focus();
              }
            }}
            className="h-12 w-full rounded-xl border border-slate-200 bg-slate-50/80 text-center font-mono text-lg font-bold text-[#0F294A] outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10 sm:h-14 sm:text-xl"
          />
        ))}
      </div>

      <div className="flex items-center justify-between text-sm">
        <span className="text-slate-500">¿No recibiste el código?</span>
        <button
          type="button"
          disabled={enviando}
          onClick={onReenviar}
          className="inline-flex items-center gap-1.5 font-semibold text-[#2563EB] hover:underline disabled:opacity-50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Reenviar código
        </button>
      </div>

      <div className="flex gap-2.5 pt-1">
        <button
          type="button"
          onClick={onVolver}
          aria-label="Volver al paso anterior"
          className="rounded-xl border border-slate-200 px-4 py-3 text-slate-600 transition hover:bg-slate-50"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>
        <button
          type="submit"
          disabled={enviando || digitos.join("").length !== 6}
          className="inline-flex flex-1 items-center justify-center rounded-xl bg-[#0F294A] py-3.5 text-[15px] font-semibold text-white transition hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400"
        >
          {enviando ? <Loader2 className="h-4 w-4 animate-spin" /> : "Completar registro"}
        </button>
      </div>
    </form>
  );
}
