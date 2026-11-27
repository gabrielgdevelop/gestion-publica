"use client";

import { useState } from "react";
import { AlertTriangle, CheckCircle2, KeyRound, Loader2, ShieldAlert, X } from "lucide-react";
import {
  ejecutarAutogestionEjecutiva,
  solicitarOtpEjecutivo,
} from "../services/backoffice.service";

interface PresidentialOtpModalProps {
  abierto: boolean;
  solicitudId: string;
  codigoExpediente: string;
  tramiteTitulo: string;
  onCerrar: () => void;
  onCompletado: (mensaje: string) => void;
}

export function PresidentialOtpModal({
  abierto,
  solicitudId,
  codigoExpediente,
  tramiteTitulo,
  onCerrar,
  onCompletado,
}: PresidentialOtpModalProps) {
  const [paso, setPaso] = useState<"solicitar" | "confirmar">("solicitar");
  const [otpCodigo, setOtpCodigo] = useState("");
  const [justificacion, setJustificacion] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [infoOtp, setInfoOtp] = useState<string | null>(null);

  if (!abierto) return null;

  const handleSolicitarOtp = async () => {
    setCargando(true);
    setError(null);
    try {
      const res = await solicitarOtpEjecutivo(solicitudId);
      setInfoOtp(res.detail || "Código OTP de 6 dígitos enviado a tu correo institucional.");
      setPaso("confirmar");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo solicitar el código OTP.");
    } finally {
      setCargando(false);
    }
  };

  const handleConfirmar = async (e: React.FormEvent) => {
    e.preventDefault();
    const codigoLimpio = otpCodigo.replace(/\D/g, "");
    if (codigoLimpio.length !== 6) {
      setError("Ingresa el código OTP numérico de 6 dígitos.");
      return;
    }
    if (justificacion.trim().length < 15) {
      setError("La justificación ejecutiva escrita debe tener al menos 15 caracteres.");
      return;
    }

    setCargando(true);
    setError(null);
    try {
      const res = await ejecutarAutogestionEjecutiva(
        solicitudId,
        codigoLimpio,
        justificacion.trim()
      );
      onCompletado(
        `Autogestión Ejecutiva completada para ${codigoExpediente}. Alerta de auditoría #${
          res.alerta_anticorrupcion_id ?? "registrada"
        } enviada a Inspectoría.`
      );
      setOtpCodigo("");
      setJustificacion("");
      setPaso("solicitar");
      onCerrar();
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "No se pudo completar la autogestión ejecutiva."
      );
    } finally {
      setCargando(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
      onClick={onCerrar}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="otp-ejecutivo-title"
        className="animate-modal-enter w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-100 text-amber-700">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wide text-amber-700">
                Facultad Exclusiva · Presidente de Institución
              </p>
              <h2 id="otp-ejecutivo-title" className="text-lg font-bold text-[#0F294A]">
                Autogestión Ejecutiva Auditada (OTP)
              </h2>
            </div>
          </div>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar modal"
            className="inline-flex h-8 w-8 items-center justify-center rounded-full text-slate-500 hover:bg-slate-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 rounded-2xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs leading-relaxed text-amber-950">
          <div className="flex items-start gap-2">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <p className="font-bold">Trazabilidad Anticorrupción Obligatoria</p>
              <p className="mt-0.5">
                Aprobar el expediente <strong className="font-mono">{codigoExpediente}</strong> ({tramiteTitulo})
                por vía ejecutiva exige doble factor OTP y genera automáticamente una{" "}
                <strong>Alerta Inmutable en Inspectoría</strong> visible en{" "}
                <span className="font-mono">/investigaciones</span>.
              </p>
            </div>
          </div>
        </div>

        {error && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
            {error}
          </div>
        )}

        {infoOtp && paso === "confirmar" && (
          <div className="mt-3 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            {infoOtp}
          </div>
        )}

        {paso === "solicitar" ? (
          <div className="mt-5 space-y-4">
            <p className="text-xs leading-relaxed text-slate-600">
              Para continuar, enviaremos un código temporal de 6 dígitos (OTP) a tu correo
              institucional oficial. Tendrás 10 minutos para completar la firma ejecutiva.
            </p>
            <div className="flex flex-wrap justify-end gap-2">
              <button
                type="button"
                onClick={onCerrar}
                className="rounded-xl border border-slate-200 px-4 py-2.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={cargando}
                onClick={handleSolicitarOtp}
                className="inline-flex items-center gap-2 rounded-xl bg-amber-600 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-amber-700 disabled:opacity-50"
              >
                {cargando ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <KeyRound className="h-4 w-4" />
                )}
                Solicitar código OTP
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleConfirmar} className="mt-4 space-y-4">
            <div>
              <label
                htmlFor="otp-ejecutivo-input"
                className="block text-xs font-bold text-[#0F294A]"
              >
                Código OTP de 6 dígitos
              </label>
              <input
                id="otp-ejecutivo-input"
                type="text"
                inputMode="numeric"
                maxLength={6}
                required
                value={otpCodigo}
                onChange={(e) => setOtpCodigo(e.target.value.replace(/\D/g, "").slice(0, 6))}
                placeholder="Ej. 482910"
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 font-mono text-base font-bold tracking-[0.35em] text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="justificacion-ejecutiva-input"
                className="block text-xs font-bold text-[#0F294A]"
              >
                Justificación ejecutiva escrita (mínimo 15 caracteres)
              </label>
              <textarea
                id="justificacion-ejecutiva-input"
                rows={3}
                required
                minLength={15}
                value={justificacion}
                onChange={(e) => setJustificacion(e.target.value)}
                placeholder="Ej. Renovación urgente de credencial oficial bajo acto administrativo N° 042-2026..."
                className="mt-1.5 min-h-[88px] max-h-[220px] w-full resize-y rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-900 focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
              <p className="mt-1 text-[11px] text-slate-400">
                Caracteres ingresados: {justificacion.trim().length} / 15 mínimo
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <button
                type="button"
                disabled={cargando}
                onClick={handleSolicitarOtp}
                className="text-xs font-semibold text-[#2563EB] hover:underline"
              >
                Reenviar código OTP
              </button>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={onCerrar}
                  className="rounded-xl border border-slate-200 px-4 py-2.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={cargando}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
                >
                  {cargando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  Firmar y Aprobar con Auditoría
                </button>
              </div>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
