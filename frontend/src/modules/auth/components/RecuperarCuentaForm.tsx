"use client";

import { useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Mail,
  Phone,
  Search,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { establecerUsuarioSesion } from "@/core/api/apiClient";
import {
  buscarCuentaRecuperacion,
  completarRecuperacionCuenta,
  verificarAccesoRecuperacion,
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
    tiene_telefono: boolean;
    telefono_enmascarado: string | null;
  } | null>(null);
  const [metodoPaso2, setMetodoPaso2] = useState<"telefono" | "ultima_clave">("telefono");
  const [telefono, setTelefono] = useState("");
  const [ultimaPass, setUltimaPass] = useState("");
  const [verUltimaPass, setVerUltimaPass] = useState(false);

  const [requiereOtp, setRequiereOtp] = useState(true);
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
        tiene_telefono: res.tiene_telefono,
        telefono_enmascarado: res.telefono_enmascarado,
      });
      setMetodoPaso2(res.tiene_telefono ? "telefono" : "ultima_clave");
      setPaso(2);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No encontramos ninguna cuenta con ese correo.");
    } finally {
      setEnviando(false);
    }
  };

  const handleVerificarPaso2 = async (e: React.FormEvent) => {
    e.preventDefault();
    onError(null);
    setAviso(null);
    setEnviando(true);
    try {
      const res = await verificarAccesoRecuperacion(
        metodoPaso2 === "telefono"
          ? {
              email: email.trim().toLowerCase(),
              metodo: "telefono",
              telefono: telefono.trim(),
            }
          : {
              email: email.trim().toLowerCase(),
              metodo: "ultima_clave",
              ultima_password: ultimaPass,
            }
      );
      setRequiereOtp(res.requiere_otp);
      setAviso(res.detail);
      setPaso(3);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No pudimos validar tu información.");
    } finally {
      setEnviando(false);
    }
  };

  const handleEnviarCodigoDirecto = async () => {
    onError(null);
    setAviso(null);
    setEnviando(true);
    try {
      const res = await verificarAccesoRecuperacion({
        email: email.trim().toLowerCase(),
        metodo: "otp_correo",
      });
      setRequiereOtp(true);
      setAviso(res.detail);
      setPaso(3);
    } catch (err: unknown) {
      onError(err instanceof Error ? err.message : "No pudimos enviar el código al correo.");
    } finally {
      setEnviando(false);
    }
  };

  const handleCompletar = async (e: React.FormEvent) => {
    e.preventDefault();
    onError(null);
    if (requiereOtp && codigo.replace(/\D/g, "").length !== 6) {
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
        codigo: requiereOtp ? codigo.replace(/\D/g, "") : "",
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
              ? metodoPaso2 === "telefono"
                ? "Confirma tu número de teléfono"
                : "Confirma tu última contraseña"
              : requiereOtp
                ? "Verifica el código y cambia tu clave"
                : "Define tu nueva contraseña"}
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          {paso === 1
            ? "Ingresa el correo electrónico asociado a tu cuenta para localizarla."
            : paso === 2
              ? metodoPaso2 === "telefono"
                ? "Escribe el teléfono asociado a tu cuenta para enviarte un código seguro a tu correo."
                : "Si recuerdas tu última contraseña, podrás cambiarla de inmediato. Si no la recuerdas, te enviamos un código al correo."
              : requiereOtp
                ? "Ingresa el código de 6 dígitos enviado a tu correo y define una nueva contraseña para entrar."
                : "Tu última contraseña fue verificada. Escribe tu nueva contraseña para ingresar automáticamente."}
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
              {email}
              {cuentaInfo.telefono_enmascarado ? ` · ${cuentaInfo.telefono_enmascarado}` : ""}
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
        <form onSubmit={handleVerificarPaso2} className="space-y-4">
          {metodoPaso2 === "telefono" ? (
            <div>
              <label htmlFor="rec-cuenta-tel" className={AUTH_LABEL_CLASS}>
                Número de teléfono registrado ({cuentaInfo?.telefono_enmascarado})
              </label>
              <input
                id="rec-cuenta-tel"
                type="tel"
                required
                autoFocus
                value={telefono}
                onChange={(e) => setTelefono(e.target.value)}
                placeholder="Ej. 04141234567"
                className={`${AUTH_INPUT_CLASS} font-mono`}
              />
              <p className="mt-1 text-[11px] text-slate-400">
                Al confirmar tu teléfono, enviaremos un código de verificación a tu correo.
              </p>
            </div>
          ) : (
            <div>
              <label htmlFor="rec-cuenta-ultpass" className={AUTH_LABEL_CLASS}>
                Última contraseña utilizada
              </label>
              <div className="relative">
                <input
                  id="rec-cuenta-ultpass"
                  type={verUltimaPass ? "text" : "password"}
                  required
                  autoFocus
                  value={ultimaPass}
                  onChange={(e) => setUltimaPass(e.target.value)}
                  placeholder="Escribe la última contraseña que recuerdes"
                  className={`${AUTH_INPUT_CLASS} pr-11`}
                />
                <button
                  type="button"
                  onClick={() => setVerUltimaPass((v) => !v)}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {verUltimaPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <p className="mt-1 text-[11px] text-slate-400">
                Si coincide, podrás cambiar tu contraseña inmediatamente sin esperar código.
              </p>
            </div>
          )}

          <button
            type="submit"
            disabled={
              enviando ||
              (metodoPaso2 === "telefono"
                ? telefono.replace(/\D/g, "").length < 7
                : ultimaPass.length < 4)
            }
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
          >
            {metodoPaso2 === "telefono" ? (
              <Phone className="h-4 w-4" />
            ) : (
              <KeyRound className="h-4 w-4" />
            )}
            {enviando
              ? "Verificando..."
              : metodoPaso2 === "telefono"
                ? "Verificar teléfono y enviar código"
                : "Verificar contraseña y cambiarla"}
          </button>

          <div className="flex flex-col gap-2 border-t border-slate-100 pt-3">
            {metodoPaso2 === "telefono" && (
              <button
                type="button"
                disabled={enviando}
                onClick={() => {
                  onError(null);
                  setMetodoPaso2("ultima_clave");
                }}
                className="w-full rounded-xl border border-slate-200 bg-white py-2.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
              >
                Probar con mi última contraseña
              </button>
            )}
            <button
              type="button"
              disabled={enviando}
              onClick={() => void handleEnviarCodigoDirecto()}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 py-2.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
            >
              <Mail className="h-3.5 w-3.5 text-[#2563EB]" />
              No la recuerdo, envíame el código al correo
            </button>
          </div>
        </form>
      )}

      {paso === 3 && (
        <form onSubmit={handleCompletar} className="space-y-3.5">
          {requiereOtp && (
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
          )}

          <div>
            <label htmlFor="rec-cuenta-pass" className={AUTH_LABEL_CLASS}>
              Nueva contraseña (mínimo 8 caracteres)
            </label>
            <div className="relative">
              <input
                id="rec-cuenta-pass"
                type={verPass ? "text" : "password"}
                required
                autoFocus={!requiereOtp}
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
