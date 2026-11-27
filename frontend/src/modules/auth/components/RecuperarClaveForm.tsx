"use client";

import { useState } from "react";
import { ArrowLeft, CheckCircle2, Eye, EyeOff, KeyRound, Mail } from "lucide-react";
import {
  confirmarRecuperacionClave,
  solicitarRecuperacionClave,
} from "../services/auth.service";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "./authFormStyles";

interface RecuperarClaveFormProps {
  emailInicial?: string;
  onVolverLogin: (emailRecuperado?: string, mensajeExito?: string) => void;
  onError: (msg: string | null) => void;
}

export function RecuperarClaveForm({
  emailInicial = "",
  onVolverLogin,
  onError,
}: RecuperarClaveFormProps) {
  const [paso, setPaso] = useState<1 | 2>(1);
  const [email, setEmail] = useState(emailInicial);
  const [codigo, setCodigo] = useState("");
  const [nuevaPass, setNuevaPass] = useState("");
  const [confirmarPass, setConfirmarPass] = useState("");
  const [verPass, setVerPass] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);

  const handleSolicitar = async (e: React.FormEvent) => {
    e.preventDefault();
    onError(null);
    setAviso(null);
    setEnviando(true);
    try {
      const res = await solicitarRecuperacionClave(email.trim().toLowerCase());
      setEmail(res.email);
      setAviso(res.detail);
      setPaso(2);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No se pudo enviar el código de recuperación.");
    } finally {
      setEnviando(false);
    }
  };

  const handleConfirmar = async (e: React.FormEvent) => {
    e.preventDefault();
    onError(null);
    if (codigo.replace(/\D/g, "").length !== 6) {
      onError("Ingresa el código de 6 dígitos enviado a tu correo.");
      return;
    }
    if (nuevaPass.length < 8) {
      onError("La nueva contraseña debe tener al menos 8 caracteres.");
      return;
    }
    if (nuevaPass !== confirmarPass) {
      onError("Las contraseñas ingresadas no coinciden.");
      return;
    }
    setEnviando(true);
    try {
      const res = await confirmarRecuperacionClave({
        email: email.trim().toLowerCase(),
        codigo: codigo.replace(/\D/g, ""),
        nueva_password: nuevaPass,
        confirmar_password: confirmarPass,
      });
      onVolverLogin(email.trim().toLowerCase(), res.detail);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No se pudo cambiar la contraseña.");
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="animate-step-enter space-y-4">
      <button
        type="button"
        onClick={() => {
          onError(null);
          onVolverLogin();
        }}
        className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-[#0F294A]"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Volver a iniciar sesión
      </button>

      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-2.5 py-1 text-[11px] font-bold text-[#1D4ED8]">
          <KeyRound className="h-3.5 w-3.5" />
          Recuperar contraseña · Paso {paso} de 2
        </div>
        <h2 className="mt-2 text-xl font-bold tracking-tight text-[#0F294A]">
          {paso === 1 ? "Restablece tu contraseña" : "Ingresa el código y tu nueva clave"}
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          {paso === 1
            ? "Te enviaremos un código de 6 dígitos a tu correo registrado para confirmar el cambio."
            : `Enviamos un código de 6 dígitos a ${email}.`}
        </p>
      </div>

      {aviso && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {aviso}
        </div>
      )}

      {paso === 1 ? (
        <form onSubmit={handleSolicitar} className="space-y-4">
          <div>
            <label htmlFor="rec-clave-email" className={AUTH_LABEL_CLASS}>
              Correo electrónico registrado
            </label>
            <div className="relative">
              <input
                id="rec-clave-email"
                type="email"
                required
                autoFocus
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="nombre@correo.com"
                className={AUTH_INPUT_CLASS}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={enviando}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
          >
            <Mail className="h-4 w-4" />
            {enviando ? "Enviando código..." : "Enviar código al correo"}
          </button>
        </form>
      ) : (
        <form onSubmit={handleConfirmar} className="space-y-3.5">
          <div>
            <label htmlFor="rec-clave-otp" className={AUTH_LABEL_CLASS}>
              Código de verificación (6 dígitos)
            </label>
            <input
              id="rec-clave-otp"
              type="text"
              inputMode="numeric"
              maxLength={6}
              required
              autoFocus
              value={codigo}
              onChange={(e) => setCodigo(e.target.value.replace(/\D/g, "").slice(0, 6))}
              placeholder="000000"
              className={`${AUTH_INPUT_CLASS} font-mono text-base font-bold tracking-[0.35em]`}
            />
          </div>

          <div>
            <label htmlFor="rec-clave-nueva" className={AUTH_LABEL_CLASS}>
              Nueva contraseña (mínimo 8 caracteres)
            </label>
            <div className="relative">
              <input
                id="rec-clave-nueva"
                type={verPass ? "text" : "password"}
                required
                minLength={8}
                value={nuevaPass}
                onChange={(e) => setNuevaPass(e.target.value)}
                placeholder="Escribe tu nueva contraseña"
                className={`${AUTH_INPUT_CLASS} pr-11`}
              />
              <button
                type="button"
                onClick={() => setVerPass((v) => !v)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              >
                {verPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <div>
            <label htmlFor="rec-clave-confirmar" className={AUTH_LABEL_CLASS}>
              Confirmar nueva contraseña
            </label>
            <input
              id="rec-clave-confirmar"
              type={verPass ? "text" : "password"}
              required
              minLength={8}
              value={confirmarPass}
              onChange={(e) => setConfirmarPass(e.target.value)}
              placeholder="Repite tu nueva contraseña"
              className={AUTH_INPUT_CLASS}
            />
            {confirmarPass.length > 0 && nuevaPass !== confirmarPass && (
              <p className="mt-1 text-xs font-medium text-rose-600">
                Las contraseñas aún no coinciden.
              </p>
            )}
          </div>

          <button
            type="submit"
            disabled={enviando || nuevaPass.length < 8 || nuevaPass !== confirmarPass}
            className="w-full rounded-xl bg-[#2563EB] py-3.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
          >
            {enviando ? "Guardando nueva contraseña..." : "Cambiar contraseña"}
          </button>

          <button
            type="button"
            disabled={enviando}
            onClick={handleSolicitar}
            className="w-full text-center text-xs font-semibold text-[#2563EB] hover:underline"
          >
            Reenviar código al correo
          </button>
        </form>
      )}
    </div>
  );
}
