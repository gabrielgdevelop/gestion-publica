"use client";

import { useState } from "react";
import { AlertCircle, CheckCircle2, KeyRound, Loader2, LogOut, Mail } from "lucide-react";
import { cerrarSesionServidor, establecerUsuarioSesion } from "@/core/api/apiClient";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "@/modules/auth/components/authFormStyles";
import {
  cambiarCorreoCuenta,
  cambiarPasswordCuenta,
} from "@/modules/auth/services/auth.service";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

interface CuentaSeguridadPanelProps {
  usuario: UsuarioSesion;
  onUsuarioActualizado: (usuario: UsuarioSesion) => void;
}

export function CuentaSeguridadPanel({
  usuario,
  onUsuarioActualizado,
}: CuentaSeguridadPanelProps) {
  const [nuevoEmail, setNuevoEmail] = useState("");
  const [passCorreo, setPassCorreo] = useState("");
  const [guardandoCorreo, setGuardandoCorreo] = useState(false);
  const [msgCorreo, setMsgCorreo] = useState<{ tipo: "ok" | "err"; texto: string } | null>(null);

  const [passActual, setPassActual] = useState("");
  const [passNueva, setPassNueva] = useState("");
  const [passConfirmar, setPassConfirmar] = useState("");
  const [guardandoPass, setGuardandoPass] = useState(false);
  const [msgPass, setMsgPass] = useState<{ tipo: "ok" | "err"; texto: string } | null>(null);

  const handleCambiarCorreo = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsgCorreo(null);
    setGuardandoCorreo(true);
    try {
      const res = await cambiarCorreoCuenta({
        password_actual: passCorreo,
        nuevo_email: nuevoEmail.trim().toLowerCase(),
      });
      establecerUsuarioSesion(res.usuario);
      onUsuarioActualizado(res.usuario);
      setNuevoEmail("");
      setPassCorreo("");
      setMsgCorreo({ tipo: "ok", texto: "Tu correo electrónico fue actualizado." });
    } catch (err: unknown) {
      setMsgCorreo({
        tipo: "err",
        texto: err instanceof Error ? err.message : "No se pudo actualizar el correo.",
      });
    } finally {
      setGuardandoCorreo(false);
    }
  };

  const handleCambiarPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsgPass(null);
    if (passNueva !== passConfirmar) {
      setMsgPass({ tipo: "err", texto: "Las contraseñas nuevas no coinciden." });
      return;
    }
    setGuardandoPass(true);
    try {
      const res = await cambiarPasswordCuenta({
        password_actual: passActual,
        nueva_password: passNueva,
      });
      setPassActual("");
      setPassNueva("");
      setPassConfirmar("");
      setMsgPass({ tipo: "ok", texto: res.detail });
    } catch (err: unknown) {
      setMsgPass({
        tipo: "err",
        texto: err instanceof Error ? err.message : "No se pudo cambiar la contraseña.",
      });
    } finally {
      setGuardandoPass(false);
    }
  };

  return (
    <div className="animate-step-enter space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#0F294A]">Seguridad de la cuenta</h1>
        <p className="mt-1 text-sm text-slate-500">
          Actualiza tu correo de acceso, cambia tu contraseña o cierra tu sesión activa.
        </p>
      </div>

      {/* Cambiar correo electrónico */}
      <form
        onSubmit={handleCambiarCorreo}
        className="space-y-4 rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs"
      >
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB]/10 text-[#2563EB]">
            <Mail className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#0F294A]">Correo electrónico</h2>
            <p className="text-xs text-slate-500">
              Correo actual: <strong className="text-[#0F294A]">{usuario.email}</strong>
            </p>
          </div>
        </div>

        {msgCorreo && (
          <div
            className={`flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-xs font-medium ${
              msgCorreo.tipo === "ok"
                ? "bg-emerald-50 text-emerald-700"
                : "bg-red-50 text-red-600"
            }`}
          >
            {msgCorreo.tipo === "ok" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <AlertCircle className="h-4 w-4 shrink-0" />
            )}
            {msgCorreo.texto}
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="seg-nuevo-email" className={AUTH_LABEL_CLASS}>
              Nuevo correo electrónico
            </label>
            <input
              id="seg-nuevo-email"
              type="email"
              required
              value={nuevoEmail}
              onChange={(e) => setNuevoEmail(e.target.value)}
              placeholder="nuevo@correo.com"
              className={AUTH_INPUT_CLASS}
            />
          </div>
          <div>
            <label htmlFor="seg-pass-correo" className={AUTH_LABEL_CLASS}>
              Contraseña actual
            </label>
            <input
              id="seg-pass-correo"
              type="password"
              required
              value={passCorreo}
              onChange={(e) => setPassCorreo(e.target.value)}
              placeholder="Confirma tu contraseña"
              className={AUTH_INPUT_CLASS}
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={guardandoCorreo}
          className="inline-flex items-center gap-2 rounded-full bg-[#2563EB] px-5 py-2.5 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.26)] transition hover:bg-blue-700 disabled:opacity-50"
        >
          {guardandoCorreo && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
          Actualizar correo
        </button>
      </form>

      {/* Cambiar contraseña */}
      <form
        onSubmit={handleCambiarPassword}
        className="space-y-4 rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs"
      >
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-100 text-[#0F294A]">
            <KeyRound className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#0F294A]">Contraseña</h2>
            <p className="text-xs text-slate-500">Usa al menos 8 caracteres para proteger tu cuenta.</p>
          </div>
        </div>

        {msgPass && (
          <div
            className={`flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-xs font-medium ${
              msgPass.tipo === "ok"
                ? "bg-emerald-50 text-emerald-700"
                : "bg-red-50 text-red-600"
            }`}
          >
            {msgPass.tipo === "ok" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <AlertCircle className="h-4 w-4 shrink-0" />
            )}
            {msgPass.texto}
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label htmlFor="seg-pass-actual" className={AUTH_LABEL_CLASS}>
              Contraseña actual
            </label>
            <input
              id="seg-pass-actual"
              type="password"
              required
              value={passActual}
              onChange={(e) => setPassActual(e.target.value)}
              className={AUTH_INPUT_CLASS}
            />
          </div>
          <div>
            <label htmlFor="seg-pass-nueva" className={AUTH_LABEL_CLASS}>
              Nueva contraseña
            </label>
            <input
              id="seg-pass-nueva"
              type="password"
              required
              minLength={8}
              value={passNueva}
              onChange={(e) => setPassNueva(e.target.value)}
              className={AUTH_INPUT_CLASS}
            />
          </div>
          <div>
            <label htmlFor="seg-pass-conf" className={AUTH_LABEL_CLASS}>
              Confirmar nueva
            </label>
            <input
              id="seg-pass-conf"
              type="password"
              required
              minLength={8}
              value={passConfirmar}
              onChange={(e) => setPassConfirmar(e.target.value)}
              className={AUTH_INPUT_CLASS}
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={guardandoPass}
          className="inline-flex items-center gap-2 rounded-full bg-[#0F294A] px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
        >
          {guardandoPass && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
          Cambiar contraseña
        </button>
      </form>

      {/* Cierre de sesión */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs">
        <div>
          <h2 className="text-sm font-bold text-[#0F294A]">Sesión activa</h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Cierra tu sesión de forma segura en este navegador cuando termines tus trámites.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void cerrarSesionServidor()}
          className="inline-flex items-center gap-2 rounded-full border border-red-200 bg-red-50/70 px-4 py-2 text-xs font-semibold text-red-600 transition hover:bg-red-100"
        >
          <LogOut className="h-3.5 w-3.5" />
          Cerrar sesión
        </button>
      </section>
    </div>
  );
}
