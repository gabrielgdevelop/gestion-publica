"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  X,
  ArrowRight,
  ArrowLeft,
  Eye,
  EyeOff,
  AlertCircle,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { guardarSesion } from "@/core/api/apiClient";
import { CustomSelect } from "@/core/ui/CustomSelect";
import {
  obtenerTiposDocumento,
  iniciarRegistroCiudadano,
  confirmarRegistroCiudadano,
  iniciarSesionPorCorreo,
} from "../services/auth.service";
import type { TipoDocumento, TipoPersona, UsuarioSesion } from "../types/auth.types";

interface AuthGateModalProps {
  abierto: boolean;
  onCerrar: () => void;
  onAutenticado: (usuario: UsuarioSesion) => void;
}

export function AuthGateModal({ abierto, onCerrar, onAutenticado }: AuthGateModalProps) {
  const [modo, setModo] = useState<"registro" | "login">("registro");
  const [paso, setPaso] = useState<1 | 2 | 3>(1);

  // Paso 1: Correo y contraseña
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [verPassword, setVerPassword] = useState(false);

  // Paso 2: Identidad y documento (sin ubicación: se registra luego desde el perfil o al necesitarlo)
  const [tipoPersona, setTipoPersona] = useState<TipoPersona>("NATURAL");
  const [tiposDoc, setTiposDoc] = useState<TipoDocumento[]>([]);
  const [tipoDocId, setTipoDocId] = useState("");
  const [numeroDoc, setNumeroDoc] = useState("");

  const [nombres, setNombres] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [nombreOrganizacion, setNombreOrganizacion] = useState("");
  const [firmaPersonal, setFirmaPersonal] = useState("");

  // Paso 3: Código de confirmación enviado al correo
  const [digitos, setDigitos] = useState<string[]>(["", "", "", "", "", ""]);
  const inputsOtpRef = useRef<(HTMLInputElement | null)[]>([]);

  // Inicio de sesión
  const [emailLogin, setEmailLogin] = useState("");
  const [passwordLogin, setPasswordLogin] = useState("");

  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [avisoReenvio, setAvisoReenvio] = useState<string | null>(null);

  useEffect(() => {
    if (!abierto || tiposDoc.length > 0) return;
    obtenerTiposDocumento()
      .then((lista) => setTiposDoc(lista))
      .catch((err) => setError(err.message));
  }, [abierto, tiposDoc.length]);

  const tiposDocAplicables = useMemo(() => {
    return tiposDoc.filter(
      (t) => !t.aplica_a || t.aplica_a === "AMBOS" || t.aplica_a === tipoPersona
    );
  }, [tiposDoc, tipoPersona]);

  useEffect(() => {
    if (tiposDocAplicables.length === 0) return;
    const existeActual = tiposDocAplicables.some((t) => t.id === tipoDocId);
    if (!existeActual) {
      setTipoDocId(tiposDocAplicables[0].id);
    }
  }, [tiposDocAplicables, tipoDocId]);

  if (!abierto) return null;

  const tipoDocActual = tiposDocAplicables.find((t) => t.id === tipoDocId);
  const esPasaporte = tipoDocActual?.codigo === "P";
  const emailValido = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
  const passwordValida = password.length >= 8;

  const paso2Valido =
    Boolean(tipoDocId) &&
    numeroDoc.length >= 6 &&
    (tipoPersona === "NATURAL"
      ? nombres.trim().length > 0 && apellidos.trim().length > 0
      : nombreOrganizacion.trim().length > 0 && firmaPersonal.trim().length > 0);

  const enviarCodigoRegistro = async (esReenvio = false) => {
    setError(null);
    setAvisoReenvio(null);
    setEnviando(true);
    try {
      await iniciarRegistroCiudadano({
        email: email.trim().toLowerCase(),
        password,
        tipo_persona: tipoPersona,
        tipo_documento_id: tipoDocId,
        numero_documento: numeroDoc,
        nombres: tipoPersona === "NATURAL" ? nombres.trim() : "",
        apellidos: tipoPersona === "NATURAL" ? apellidos.trim() : "",
        nombre_organizacion: tipoPersona === "ORGANIZACION" ? nombreOrganizacion.trim() : "",
        firma_personal: tipoPersona === "ORGANIZACION" ? firmaPersonal.trim() : "",
      });
      setDigitos(["", "", "", "", "", ""]);
      setPaso(3);
      if (esReenvio) {
        setAvisoReenvio("Hemos enviado un nuevo código a tu correo.");
      }
      setTimeout(() => inputsOtpRef.current[0]?.focus(), 80);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Verifica los datos ingresados.");
    } finally {
      setEnviando(false);
    }
  };

  const handlePaso1 = (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailValido || !passwordValida) return;
    setError(null);
    setPaso(2);
  };

  const handlePaso2 = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!paso2Valido) return;
    await enviarCodigoRegistro(false);
  };

  const handlePaso3 = async (e: React.FormEvent) => {
    e.preventDefault();
    const codigo = digitos.join("");
    if (codigo.length !== 6) return;
    setError(null);
    setEnviando(true);
    try {
      const res = await confirmarRegistroCiudadano(email.trim().toLowerCase(), codigo);
      guardarSesion(res.access, res.refresh, res.usuario);
      onAutenticado(res.usuario);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Código incorrecto o expirado.");
    } finally {
      setEnviando(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setEnviando(true);
    try {
      const res = await iniciarSesionPorCorreo(emailLogin.trim().toLowerCase(), passwordLogin);
      guardarSesion(res.access, res.refresh, res.usuario);
      onAutenticado(res.usuario);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Correo o contraseña incorrectos.");
    } finally {
      setEnviando(false);
    }
  };

  const handleCambioDigito = (index: number, valor: string) => {
    const limpio = valor.replace(/\D/g, "").slice(-1);
    const nuevos = [...digitos];
    nuevos[index] = limpio;
    setDigitos(nuevos);
    if (limpio && index < 5) inputsOtpRef.current[index + 1]?.focus();
  };

  const handlePegarCodigo = (e: React.ClipboardEvent) => {
    e.preventDefault();
    const pegado = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    if (!pegado) return;
    const nuevos = ["", "", "", "", "", ""];
    pegado.split("").forEach((c, i) => (nuevos[i] = c));
    setDigitos(nuevos);
    inputsOtpRef.current[Math.min(pegado.length, 5)]?.focus();
  };

  const inputClass =
    "w-full rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-3 text-[15px] text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10";
  const labelClass = "mb-1.5 block text-[13px] font-medium text-slate-700";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs">
      <div className="animate-modal-enter relative w-full max-w-md rounded-3xl border border-slate-200 bg-white p-7 shadow-2xl sm:p-8">
        <button
          type="button"
          onClick={onCerrar}
          aria-label="Cerrar"
          className="absolute right-5 top-5 rounded-full p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
        >
          <X className="h-4 w-4" />
        </button>

        {error && (
          <div className="mb-5 flex items-center gap-2 rounded-xl bg-red-50 px-3.5 py-2.5 text-sm font-medium text-red-600">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {modo === "registro" ? (
          <>
            <div className="mb-6 flex gap-2 pr-8">
              {[1, 2, 3].map((n) => (
                <div
                  key={n}
                  className={`h-1.5 flex-1 rounded-full transition-all duration-300 ${
                    paso >= n ? "bg-[#2563EB]" : "bg-slate-100"
                  }`}
                />
              ))}
            </div>

            {paso === 1 && (
              <form onSubmit={handlePaso1} className="animate-step-enter space-y-4">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">
                    Crea tu cuenta
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Solo te tomará un minuto empezar a gestionar tus trámites.
                  </p>
                </div>

                <div>
                  <label htmlFor="reg-email" className={labelClass}>
                    Correo electrónico
                  </label>
                  <input
                    id="reg-email"
                    type="email"
                    required
                    autoFocus
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="nombre@correo.com"
                    className={inputClass}
                  />
                </div>

                <div>
                  <label htmlFor="reg-pass" className={labelClass}>
                    Contraseña
                  </label>
                  <div className="relative">
                    <input
                      id="reg-pass"
                      type={verPassword ? "text" : "password"}
                      required
                      minLength={8}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Mínimo 8 caracteres"
                      className={`${inputClass} pr-11`}
                    />
                    <button
                      type="button"
                      onClick={() => setVerPassword(!verPassword)}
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
            )}

            {paso === 2 && (
              <form onSubmit={handlePaso2} className="animate-step-enter space-y-4">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">
                    Identidad y documento
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Podrás completar tu ubicación más adelante desde tu perfil.
                  </p>
                </div>

                <div className="grid grid-cols-2 rounded-xl bg-slate-100 p-1">
                  <button
                    type="button"
                    onClick={() => setTipoPersona("NATURAL")}
                    className={`rounded-lg py-2.5 text-sm font-semibold transition ${
                      tipoPersona === "NATURAL"
                        ? "bg-white text-[#0F294A] shadow-xs"
                        : "text-slate-500 hover:text-slate-700"
                    }`}
                  >
                    Persona Natural
                  </button>
                  <button
                    type="button"
                    onClick={() => setTipoPersona("ORGANIZACION")}
                    className={`rounded-lg py-2.5 text-sm font-semibold transition ${
                      tipoPersona === "ORGANIZACION"
                        ? "bg-white text-[#0F294A] shadow-xs"
                        : "text-slate-500 hover:text-slate-700"
                    }`}
                  >
                    Organización
                  </button>
                </div>

                <div>
                  <label htmlFor="reg-doc" className={labelClass}>
                    Documento de identidad
                  </label>
                  <div className="flex gap-2.5">
                    <CustomSelect
                      className="w-24 shrink-0"
                      ariaLabel="Tipo de documento"
                      value={tipoDocId}
                      onChange={setTipoDocId}
                      placeholder="Tipo"
                      options={tiposDocAplicables.map((t) => ({
                        value: t.id,
                        label: t.codigo,
                        sublabel: t.nombre,
                      }))}
                    />
                    <input
                      id="reg-doc"
                      type="text"
                      required
                      inputMode={esPasaporte ? "text" : "numeric"}
                      value={numeroDoc}
                      onChange={(e) =>
                        setNumeroDoc(
                          esPasaporte
                            ? e.target.value.replace(/[^A-Za-z0-9]/g, "").toUpperCase()
                            : e.target.value.replace(/\D/g, "")
                        )
                      }
                      placeholder={`Ej. ${tipoDocActual?.codigo === "J" ? "401234567" : "25481920"}`}
                      className={`${inputClass} font-mono`}
                    />
                  </div>
                </div>

                {tipoPersona === "NATURAL" ? (
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label htmlFor="reg-nombres" className={labelClass}>
                        Nombres
                      </label>
                      <input
                        id="reg-nombres"
                        type="text"
                        required
                        value={nombres}
                        onChange={(e) => setNombres(e.target.value)}
                        placeholder="Tus nombres"
                        className={inputClass}
                      />
                    </div>
                    <div>
                      <label htmlFor="reg-apellidos" className={labelClass}>
                        Apellidos
                      </label>
                      <input
                        id="reg-apellidos"
                        type="text"
                        required
                        value={apellidos}
                        onChange={(e) => setApellidos(e.target.value)}
                        placeholder="Tus apellidos"
                        className={inputClass}
                      />
                    </div>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div>
                      <label htmlFor="reg-org" className={labelClass}>
                        Nombre de la organización
                      </label>
                      <input
                        id="reg-org"
                        type="text"
                        required
                        value={nombreOrganizacion}
                        onChange={(e) => setNombreOrganizacion(e.target.value)}
                        placeholder="Razón social"
                        className={inputClass}
                      />
                    </div>
                    <div>
                      <label htmlFor="reg-firma" className={labelClass}>
                        Firma personal o comercial
                      </label>
                      <input
                        id="reg-firma"
                        type="text"
                        required
                        value={firmaPersonal}
                        onChange={(e) => setFirmaPersonal(e.target.value)}
                        placeholder="Nombre comercial"
                        className={inputClass}
                      />
                    </div>
                  </div>
                )}

                <div className="flex gap-2.5 pt-2">
                  <button
                    type="button"
                    onClick={() => setPaso(1)}
                    aria-label="Volver al paso anterior"
                    className="rounded-xl border border-slate-200 px-4 py-3 text-slate-600 transition hover:bg-slate-50"
                  >
                    <ArrowLeft className="h-4 w-4" />
                  </button>
                  <button
                    type="submit"
                    disabled={enviando || !paso2Valido}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3.5 text-[15px] font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-200 disabled:text-slate-400"
                  >
                    {enviando ? <Loader2 className="h-4 w-4 animate-spin" /> : "Enviar código"}
                  </button>
                </div>
              </form>
            )}

            {paso === 3 && (
              <form onSubmit={handlePaso3} className="animate-step-enter space-y-5">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">
                    Confirma tu correo
                  </h2>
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

                <div className="flex justify-between gap-2" onPaste={handlePegarCodigo}>
                  {digitos.map((d, idx) => (
                    <input
                      key={idx}
                      ref={(el) => {
                        inputsOtpRef.current[idx] = el;
                      }}
                      type="text"
                      inputMode="numeric"
                      maxLength={1}
                      aria-label={`Dígito ${idx + 1} del código`}
                      value={d}
                      onChange={(e) => handleCambioDigito(idx, e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Backspace" && !digitos[idx] && idx > 0) {
                          inputsOtpRef.current[idx - 1]?.focus();
                        }
                      }}
                      className="h-14 w-12 rounded-xl border border-slate-200 bg-slate-50/80 text-center font-mono text-xl font-bold text-[#0F294A] outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                    />
                  ))}
                </div>

                <div className="flex items-center justify-between text-sm">
                  <span className="text-slate-500">¿No recibiste el código?</span>
                  <button
                    type="button"
                    disabled={enviando}
                    onClick={() => enviarCodigoRegistro(true)}
                    className="inline-flex items-center gap-1.5 font-semibold text-[#2563EB] hover:underline disabled:opacity-50"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Reenviar código
                  </button>
                </div>

                <div className="flex gap-2.5 pt-1">
                  <button
                    type="button"
                    onClick={() => setPaso(2)}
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
            )}
          </>
        ) : (
          <form onSubmit={handleLogin} className="animate-step-enter space-y-4">
            <div>
              <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Inicia sesión</h2>
              <p className="mt-1 text-sm text-slate-500">
                Accede con tu correo para ver tus trámites y expedientes.
              </p>
            </div>

            <div>
              <label htmlFor="login-email" className={labelClass}>
                Correo electrónico
              </label>
              <input
                id="login-email"
                type="email"
                required
                autoFocus
                value={emailLogin}
                onChange={(e) => setEmailLogin(e.target.value)}
                placeholder="nombre@correo.com"
                className={inputClass}
              />
            </div>

            <div>
              <label htmlFor="login-pass" className={labelClass}>
                Contraseña
              </label>
              <div className="relative">
                <input
                  id="login-pass"
                  type={verPassword ? "text" : "password"}
                  required
                  value={passwordLogin}
                  onChange={(e) => setPasswordLogin(e.target.value)}
                  placeholder="Tu contraseña"
                  className={`${inputClass} pr-11`}
                />
                <button
                  type="button"
                  onClick={() => setVerPassword(!verPassword)}
                  aria-label={verPassword ? "Ocultar contraseña" : "Ver contraseña"}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {verPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={enviando}
              className="mt-2 w-full rounded-xl bg-[#2563EB] py-3.5 text-[15px] font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
            >
              {enviando ? "Entrando..." : "Entrar"}
            </button>
          </form>
        )}

        <div className="mt-6 border-t border-slate-100 pt-4 text-center text-sm text-slate-500">
          {modo === "registro" ? (
            <>
              ¿Ya tienes cuenta?{" "}
              <button
                type="button"
                onClick={() => {
                  setError(null);
                  setModo("login");
                }}
                className="font-semibold text-[#2563EB] hover:underline"
              >
                Inicia sesión
              </button>
            </>
          ) : (
            <>
              ¿No tienes cuenta?{" "}
              <button
                type="button"
                onClick={() => {
                  setError(null);
                  setModo("registro");
                  setPaso(1);
                }}
                className="font-semibold text-[#2563EB] hover:underline"
              >
                Regístrate
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
