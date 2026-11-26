"use client";

import { ArrowRight, Eye, EyeOff } from "lucide-react";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "./authFormStyles";

interface RegistroPasoCredencialesProps {
  email: string;
  password: string;
  verPassword: boolean;
  emailValido: boolean;
  passwordValida: boolean;
  onEmailChange: (value: string) => void;
  onPasswordChange: (value: string) => void;
  onToggleVerPassword: () => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function RegistroPasoCredenciales({
  email,
  password,
  verPassword,
  emailValido,
  passwordValida,
  onEmailChange,
  onPasswordChange,
  onToggleVerPassword,
  onSubmit,
}: RegistroPasoCredencialesProps) {
  return (
    <form onSubmit={onSubmit} className="animate-step-enter space-y-4">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Crea tu cuenta</h2>
        <p className="mt-1 text-sm text-slate-500">
          Solo te tomará un minuto empezar a gestionar tus trámites.
        </p>
      </div>

      <div>
        <label htmlFor="reg-email" className={AUTH_LABEL_CLASS}>
          Correo electrónico
        </label>
        <input
          id="reg-email"
          type="email"
          required
          autoFocus
          value={email}
          onChange={(e) => onEmailChange(e.target.value)}
          placeholder="nombre@correo.com"
          className={AUTH_INPUT_CLASS}
        />
      </div>

      <div>
        <label htmlFor="reg-pass" className={AUTH_LABEL_CLASS}>
          Contraseña
        </label>
        <div className="relative">
          <input
            id="reg-pass"
            type={verPassword ? "text" : "password"}
            required
            minLength={8}
            value={password}
            onChange={(e) => onPasswordChange(e.target.value)}
            placeholder="Mínimo 8 caracteres"
            className={`${AUTH_INPUT_CLASS} pr-11`}
          />
          <button
            type="button"
            onClick={onToggleVerPassword}
            aria-label={verPassword ? "Ocultar contraseña" : "Ver contraseña"}
            className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
          >
            {verPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
      </div>

      <button
        type="submit"
        disabled={!emailValido || !passwordValida}
        className="mt-2 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3.5 text-[15px] font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-200 disabled:text-slate-400"
      >
        Continuar
        <ArrowRight className="h-4 w-4" />
      </button>
    </form>
  );
}
