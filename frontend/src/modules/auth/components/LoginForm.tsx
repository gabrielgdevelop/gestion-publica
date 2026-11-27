"use client";

import { Eye, EyeOff } from "lucide-react";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "./authFormStyles";

interface LoginFormProps {
  email: string;
  password: string;
  verPassword: boolean;
  enviando: boolean;
  onEmailChange: (value: string) => void;
  onPasswordChange: (value: string) => void;
  onToggleVerPassword: () => void;
  onSubmit: (e: React.FormEvent) => void;
  onRecuperarClave: () => void;
  onRecuperarCuenta: () => void;
}

export function LoginForm({
  email,
  password,
  verPassword,
  enviando,
  onEmailChange,
  onPasswordChange,
  onToggleVerPassword,
  onSubmit,
  onRecuperarClave,
  onRecuperarCuenta,
}: LoginFormProps) {
  return (
    <form onSubmit={onSubmit} className="animate-step-enter space-y-4">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Inicia sesión</h2>
        <p className="mt-1 text-sm text-slate-500">
          Accede con tu correo para ver tus trámites y expedientes.
        </p>
      </div>

      <div>
        <label htmlFor="login-email" className={AUTH_LABEL_CLASS}>
          Correo electrónico
        </label>
        <input
          id="login-email"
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
        <label htmlFor="login-pass" className={AUTH_LABEL_CLASS}>
          Contraseña
        </label>
        <div className="relative">
          <input
            id="login-pass"
            type={verPassword ? "text" : "password"}
            required
            value={password}
            onChange={(e) => onPasswordChange(e.target.value)}
            placeholder="Tu contraseña"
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

      <div className="flex items-center justify-end">
        <button
          type="button"
          onClick={onRecuperarClave}
          className="text-xs font-semibold text-[#2563EB] hover:underline"
        >
          ¿Olvidaste tu contraseña?
        </button>
      </div>

      <button
        type="submit"
        disabled={enviando}
        className="mt-1 w-full rounded-xl bg-[#2563EB] py-3.5 text-[15px] font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
      >
        {enviando ? "Entrando..." : "Entrar"}
      </button>

      <div className="pt-1 text-center">
        <button
          type="button"
          onClick={onRecuperarCuenta}
          className="text-xs font-semibold text-slate-500 transition hover:text-[#0F294A] hover:underline"
        >
          ¿Problemas para acceder? Recuperar mi cuenta
        </button>
      </div>
    </form>
  );
}
