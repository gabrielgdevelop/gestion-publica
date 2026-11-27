"use client";

import { useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  IdCard,
  Search,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { establecerUsuarioSesion } from "@/core/api/apiClient";
import {
  buscarCuentaRecuperacion,
  completarRecuperacionCuenta,
  verificarCedulaRecuperacion,
} from "../services/auth.service";
import type { UsuarioSesion } from "../types/auth.types";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "./authFormStyles";

interface RecuperarCuentaFormProps {
  emailInicial?: string;
  onVolverLogin: () => void;
  onAutenticado: (usuario: UsuarioSesion) => void;
  onError: (msg: string | null) => void;
}

export function RecuperarCuentaForm({
  emailInicial = "",
  onVolverLogin,
  onAutenticado,
  onError,
}: RecuperarCuentaFormProps) {
  const [paso, setPaso] = useState<1 | 2 | 3>(1);
  const [email, setEmail] = useState(emailInicial);
  const [cuentaInfo, setCuentaInfo] = useState<{
    nombre_enmascarado: string;
    tipo_documento: string;
    documento_enmascarado: string;
  } | null>(null);
  const [cedula, setCedula] = useState("");
  const [codigo, setCodigo] = useState("");
  const [nuevaPass, setNuevaPass] = useState("");
  const [confirmarPass, setConfirmarPass] = useState("");
  const [verPass, setVerPass] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);

  const handleBuscarCuenta = async (e: React.FormEvent) => {
    e.preventDefault();
    onError(null);
    setAviso(null);
    setEnviando(true);
    try {
      const res = await buscarCuentaRecuperacion(email.trim().toLowerCase());
      setEmail(res.email);
      setCuentaInfo({
        nombre_enmascarado: res.nombre_enmascarado,
        tipo_documento: res.tipo_documento,
        documento_enmascarado: res.documento_enmascarado,
      });
      setPaso(2);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No encontramos ninguna cuenta con ese correo.");
    } finally {
      setEnviando(false);
    }
  };

  const handleVerificarCedula = async (e: React.FormEvent) => {
    e.preventDefault();
    onError(null);
    setAviso(null);
    setEnviando(true);
    try {
      const res = await verificarCedulaRecuperacion(email.trim().toLowerCase(), cedula.trim());
      setAviso(res.detail);
      setPaso(3);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "La cédula ingresada no coincide.");
    } finally {
      setEnviando(false);
    }
  };

  const handleCompletar = async (e: React.FormEvent) => {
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
      const res = await completarRecuperacionCuenta({
        email: email.trim().toLowerCase(),
        codigo: codigo.replace(/\D/g, ""),
        nueva_password: nuevaPass,
        confirmar_password: confirmarPass,
      });
      establecerUsuarioSesion(res.usuario);
      onAutenticado(res.usuario);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No se pudo completar la recuperación.");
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

      {/* Indicador de 3 pasos */}
      <div className="flex gap-2">
        {[1, 2, 3].map((n) => (
          <div
            key={n}
            className={`h-1.5 flex-1 rounded-full transition-all duration-300 ${
              paso >= n ? "bg-[#2563EB]" : "bg-slate-100"
            }`}
          />
        ))}
      </div>

      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-700">
          <ShieldCheck className="h-3.5 w-3.5" />
          Recuperación de Cuenta · Paso {paso} de 3
        </div>
        <h2 className="mt-2 text-xl font-bold tracking-tight text-[#0F294A]">
          {paso === 1
            ? "Encuentra tu cuenta"
            : paso === 2
              ? "Confirma tu identidad"
              : "Verifica el código y entra"}
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          {paso === 1
            ? "Ingresa el correo electrónico asociado a tu cuenta para localizarla."
            : paso === 2
              ? "Para proteger tu cuenta, verifica que conoces el número de cédula o documento asociado."
              : "Ingresa el código de 6 dígitos enviado a tu correo y define una nueva contraseña para entrar automáticamente."}
        </p>
      </div>

      {cuentaInfo && paso >= 2 && (
        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-3.5">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#0F294A] text-white">
            <UserCheck className="h-5 w-5" />
          </div>
          <div className="min-w-0 text-xs">
            <p className="font-bold text-[#0F294A]">Cuenta encontrada</p>
            <p className="truncate text-slate-600">{cuentaInfo.nombre_enmascarado}</p>
            <p className="font-mono text-[11px] text-slate-400">
              {email} · {cuentaInfo.documento_enmascarado}
            </p>
          </div>
        </div>
      )}

      {aviso && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {aviso}
        </div>
      )}

      {paso === 1 && (
        <form onSubmit={handleBuscarCuenta} className="space-y-4">
          <div>
            <label htmlFor="rec-cuenta-email" className={AUTH_LABEL_CLASS}>
              Correo electrónico asociado
            </label>
            <input
              id="rec-cuenta-email"
              type="email"
              required
              autoFocus
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="nombre@correo.com"
              className={AUTH_INPUT_CLASS}
            />
          </div>

          <button
            type="submit"
            disabled={enviando}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0F294A] py-3.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:bg-slate-300"
          >
            <Search className="h-4 w-4" />
            {enviando ? "Buscando cuenta..." : "Buscar mi cuenta"}
          </button>
        </form>
      )}

      {paso === 2 && (
        <form onSubmit={handleVerificarCedula} className="space-y-4">
          <div>
            <label htmlFor="rec-cuenta-cedula" className={AUTH_LABEL_CLASS}>
              Número de cédula o documento ({cuentaInfo?.tipo_documento || "V"})
            </label>
            <input
              id="rec-cuenta-cedula"
              type="text"
              required
              autoFocus
              value={cedula}
              onChange={(e) => setCedula(e.target.value)}
              placeholder="Ej. 32235546"
              className={`${AUTH_INPUT_CLASS} font-mono`}
            />
            <p className="mt-1 text-[11px] text-slate-400">
              Ingresa solo los números de tu documento (sin puntos). Si aciertas, enviaremos un código a tu correo.
            </p>
          </div>

          <button
            type="submit"
            disabled={enviando || cedula.replace(/\D/g, "").length < 6}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
          >
            <IdCard className="h-4 w-4" />
            {enviando ? "Verificando identidad..." : "Verificar cédula y enviar código"}
          </button>
        </form>
      )}

      {paso === 3 && (
        <form onSubmit={handleCompletar} className="space-y-3.5">
          <div>
            <label htmlFor="rec-cuenta-otp" className={AUTH_LABEL_CLASS}>
              Código enviado al correo (6 dígitos)
            </label>
            <input
              id="rec-cuenta-otp"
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
            <label htmlFor="rec-cuenta-pass" className={AUTH_LABEL_CLASS}>
              Nueva contraseña (mínimo 8 caracteres)
            </label>
            <div className="relative">
              <input
                id="rec-cuenta-pass"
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
            <label htmlFor="rec-cuenta-pass2" className={AUTH_LABEL_CLASS}>
              Confirmar nueva contraseña
            </label>
            <input
              id="rec-cuenta-pass2"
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
            className="w-full rounded-xl bg-emerald-600 py-3.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:bg-slate-300"
          >
            {enviando ? "Restableciendo y entrando..." : "Cambiar clave y entrar a mi cuenta"}
          </button>
        </form>
      )}
    </div>
  );
}
