"use client";

import { useEffect, useRef, useState } from "react";
import { X, ArrowRight, ArrowLeft, Eye, EyeOff, AlertCircle, Loader2 } from "lucide-react";
import {
  obtenerTiposDocumento,
  obtenerEstados,
  obtenerMunicipios,
  obtenerParroquias,
  iniciarRegistroCiudadano,
  confirmarRegistroCiudadano,
  iniciarSesionPorCorreo,
} from "../services/auth.service";
import type { TipoDocumento, TipoPersona, UbicacionItem, UsuarioSesion } from "../types/auth.types";

interface AuthGateModalProps {
  abierto: boolean;
  onCerrar: () => void;
  onAutenticado: (usuario: UsuarioSesion) => void;
}

export function AuthGateModal({ abierto, onCerrar, onAutenticado }: AuthGateModalProps) {
  const [modo, setModo] = useState<"registro" | "login">("registro");
  const [paso, setPaso] = useState<1 | 2 | 3>(1);

  // Step 1: Correo y contraseña
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [verPassword, setVerPassword] = useState(false);

  // Step 2: Identidad + Ubicación en cascada
  const [tipoPersona, setTipoPersona] = useState<TipoPersona>("NATURAL");
  const [tiposDoc, setTiposDoc] = useState<TipoDocumento[]>([]);
  const [tipoDocId, setTipoDocId] = useState("");
  const [numeroDoc, setNumeroDoc] = useState("");

  const [nombres, setNombres] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [nombreOrganizacion, setNombreOrganizacion] = useState("");
  const [firmaPersonal, setFirmaPersonal] = useState("");

  const [estados, setEstados] = useState<UbicacionItem[]>([]);
  const [municipios, setMunicipios] = useState<UbicacionItem[]>([]);
  const [parroquias, setParroquias] = useState<UbicacionItem[]>([]);
  const [estadoId, setEstadoId] = useState("");
  const [municipioId, setMunicipioId] = useState("");
  const [parroquiaId, setParroquiaId] = useState("");
  const [detalleDireccion, setDetalleDireccion] = useState("");

  // Step 3: Código OTP
  const [digitos, setDigitos] = useState<string[]>(["", "", "", "", "", ""]);
  const inputsOtpRef = useRef<(HTMLInputElement | null)[]>([]);

  // Login
  const [emailLogin, setEmailLogin] = useState("");
  const [passwordLogin, setPasswordLogin] = useState("");

  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!abierto) return;
    if (tiposDoc.length === 0) {
      obtenerTiposDocumento()
        .then((lista) => {
          setTiposDoc(lista);
          if (lista.length > 0) setTipoDocId(lista[0].id);
        })
        .catch((err) => setError(err.message));
    }
    if (estados.length === 0) {
      obtenerEstados()
        .then(setEstados)
        .catch((err) => setError(err.message));
    }
  }, [abierto, tiposDoc.length, estados.length]);

  const handleSeleccionarEstado = async (nuevoEstadoId: string) => {
    setEstadoId(nuevoEstadoId);
    setMunicipioId("");
    setParroquiaId("");
    setMunicipios([]);
    setParroquias([]);
    if (!nuevoEstadoId) return;
    try {
      const lista = await obtenerMunicipios(nuevoEstadoId);
      setMunicipios(lista);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error cargando municipios.");
    }
  };

  const handleSeleccionarMunicipio = async (nuevoMunicipioId: string) => {
    setMunicipioId(nuevoMunicipioId);
    setParroquiaId("");
    setParroquias([]);
    if (!nuevoMunicipioId) return;
    try {
      const lista = await obtenerParroquias(nuevoMunicipioId);
      setParroquias(lista);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error cargando parroquias.");
    }
  };

  if (!abierto) return null;

  const tipoDocActual = tiposDoc.find((t) => t.id === tipoDocId);
  const emailValido = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
  const passwordValida = password.length >= 8;

  const paso2Valido =
    Boolean(tipoDocId) &&
    numeroDoc.length >= 6 &&
    Boolean(parroquiaId) &&
    detalleDireccion.trim().length > 0 &&
    (tipoPersona === "NATURAL"
      ? nombres.trim().length > 0 && apellidos.trim().length > 0
      : nombreOrganizacion.trim().length > 0 && firmaPersonal.trim().length > 0);

  const handlePaso1 = (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailValido || !passwordValida) return;
    setError(null);
    setPaso(2);
  };

  const handlePaso2 = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!paso2Valido) return;
    setError(null);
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
        direccion: {
          parroquia_id: parroquiaId,
          detalle: detalleDireccion.trim(),
        },
      });
      setPaso(3);
      setTimeout(() => inputsOtpRef.current[0]?.focus(), 80);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Verifica los datos ingresados.");
    } finally {
      setEnviando(false);
    }
  };

  const handlePaso3 = async (e: React.FormEvent) => {
    e.preventDefault();
    const codigo = digitos.join("");
    if (codigo.length !== 6) return;
    setError(null);
    setEnviando(true);
    try {
      const res = await confirmarRegistroCiudadano(email.trim().toLowerCase(), codigo);
      localStorage.setItem("access_token", res.access);
      localStorage.setItem("refresh_token", res.refresh);
      localStorage.setItem("usuario_sesion", JSON.stringify(res.usuario));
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
      localStorage.setItem("access_token", res.access);
      localStorage.setItem("refresh_token", res.refresh);
      localStorage.setItem("usuario_sesion", JSON.stringify(res.usuario));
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

  const selectClass =
    "w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white disabled:opacity-50";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs">
      <div className="animate-modal-enter relative w-full max-w-md rounded-3xl border border-slate-200 bg-white p-6 shadow-2xl sm:p-8">
        <button
          type="button"
          onClick={onCerrar}
          aria-label="Cerrar"
          className="absolute right-5 top-5 rounded-full p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
        >
          <X className="h-4 w-4" />
        </button>

        {error && (
          <div className="mb-4 flex items-center gap-2 rounded-xl bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-600">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        {modo === "registro" ? (
          <>
            <div className="mb-6 flex gap-1.5 pr-8">
              {[1, 2, 3].map((n) => (
                <div
                  key={n}
                  className={`h-1 flex-1 rounded-full transition-all duration-300 ${
                    paso >= n ? "bg-[#2563EB]" : "bg-slate-100"
                  }`}
                />
              ))}
            </div>

            {paso === 1 && (
              <form onSubmit={handlePaso1} className="animate-step-enter space-y-4">
                <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Crea tu cuenta</h2>

                <input
                  type="email"
                  required
                  autoFocus
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Correo electrónico"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                />

                <div className="relative">
                  <input
                    type={verPassword ? "text" : "password"}
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Contraseña (mín. 8 caracteres)"
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/70 py-3 pl-4 pr-11 text-sm text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                  />
                  <button
                    type="button"
                    onClick={() => setVerPassword(!verPassword)}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  >
                    {verPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>

                <button
                  type="submit"
                  disabled={!emailValido || !passwordValida}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-200 disabled:text-slate-400"
                >
                  Siguiente
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            )}

            {paso === 2 && (
              <form onSubmit={handlePaso2} className="animate-step-enter space-y-3">
                <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Tus datos</h2>

                <div className="grid grid-cols-2 rounded-xl bg-slate-100 p-1">
                  <button
                    type="button"
                    onClick={() => setTipoPersona("NATURAL")}
                    className={`rounded-lg py-2 text-xs font-semibold transition ${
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
                    className={`rounded-lg py-2 text-xs font-semibold transition ${
                      tipoPersona === "ORGANIZACION"
                        ? "bg-white text-[#0F294A] shadow-xs"
                        : "text-slate-500 hover:text-slate-700"
                    }`}
                  >
                    Organización
                  </button>
                </div>

                <div className="flex gap-2">
                  <select
                    value={tipoDocId}
                    onChange={(e) => setTipoDocId(e.target.value)}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2.5 font-mono text-sm font-bold text-[#0F294A] outline-none focus:border-[#2563EB] focus:bg-white"
                  >
                    {tiposDoc.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.codigo}
                      </option>
                    ))}
                  </select>
                  <input
                    type="text"
                    required
                    inputMode="numeric"
                    value={numeroDoc}
                    onChange={(e) => setNumeroDoc(e.target.value.replace(/\D/g, ""))}
                    placeholder={`Número de documento (${tipoDocActual?.codigo || "V"})`}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 font-mono text-sm text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
                  />
                </div>

                {tipoPersona === "NATURAL" ? (
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      type="text"
                      required
                      value={nombres}
                      onChange={(e) => setNombres(e.target.value)}
                      placeholder="Nombres"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
                    />
                    <input
                      type="text"
                      required
                      value={apellidos}
                      onChange={(e) => setApellidos(e.target.value)}
                      placeholder="Apellidos"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
                    />
                  </div>
                ) : (
                  <div className="space-y-2">
                    <input
                      type="text"
                      required
                      value={nombreOrganizacion}
                      onChange={(e) => setNombreOrganizacion(e.target.value)}
                      placeholder="Nombre de la organización"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
                    />
                    <input
                      type="text"
                      required
                      value={firmaPersonal}
                      onChange={(e) => setFirmaPersonal(e.target.value)}
                      placeholder="Firma personal"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
                    />
                  </div>
                )}

                <div className="grid grid-cols-2 gap-2">
                  <select
                    required
                    value={estadoId}
                    onChange={(e) => handleSeleccionarEstado(e.target.value)}
                    className={selectClass}
                  >
                    <option value="">Estado</option>
                    {estados.map((e) => (
                      <option key={e.id} value={e.id}>
                        {e.nombre}
                      </option>
                    ))}
                  </select>

                  <select
                    required
                    disabled={!estadoId}
                    value={municipioId}
                    onChange={(e) => handleSeleccionarMunicipio(e.target.value)}
                    className={selectClass}
                  >
                    <option value="">Municipio</option>
                    {municipios.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.nombre}
                      </option>
                    ))}
                  </select>
                </div>

                <select
                  required
                  disabled={!municipioId}
                  value={parroquiaId}
                  onChange={(e) => setParroquiaId(e.target.value)}
                  className={selectClass}
                >
                  <option value="">Parroquia</option>
                  {parroquias.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.nombre}
                    </option>
                  ))}
                </select>

                <input
                  type="text"
                  required
                  value={detalleDireccion}
                  onChange={(e) => setDetalleDireccion(e.target.value)}
                  placeholder={
                    tipoPersona === "ORGANIZACION"
                      ? "Dirección fiscal (av., edificio, local)"
                      : "Dirección (calle, urbanización, casa)"
                  }
                  className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
                />

                <div className="flex gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => setPaso(1)}
                    className="rounded-xl border border-slate-200 px-3.5 py-3 text-slate-600 hover:bg-slate-50"
                  >
                    <ArrowLeft className="h-4 w-4" />
                  </button>
                  <button
                    type="submit"
                    disabled={enviando || !paso2Valido}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-[#2563EB] py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-200 disabled:text-slate-400"
                  >
                    {enviando ? <Loader2 className="h-4 w-4 animate-spin" /> : "Enviar código"}
                  </button>
                </div>
              </form>
            )}

            {paso === 3 && (
              <form onSubmit={handlePaso3} className="animate-step-enter space-y-5">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Confirma tu correo</h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Ingresa el código de 6 dígitos enviado a{" "}
                    <span className="font-medium text-slate-800">{email}</span>
                  </p>
                </div>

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
                      value={d}
                      onChange={(e) => handleCambioDigito(idx, e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Backspace" && !digitos[idx] && idx > 0) {
                          inputsOtpRef.current[idx - 1]?.focus();
                        }
                      }}
                      className="h-12 w-11 rounded-xl border border-slate-200 bg-slate-50/70 text-center font-mono text-lg font-bold text-[#0F294A] outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                    />
                  ))}
                </div>

                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setPaso(2)}
                    className="rounded-xl border border-slate-200 px-3.5 py-3 text-slate-600 hover:bg-slate-50"
                  >
                    <ArrowLeft className="h-4 w-4" />
                  </button>
                  <button
                    type="submit"
                    disabled={enviando || digitos.join("").length !== 6}
                    className="inline-flex flex-1 items-center justify-center rounded-xl bg-[#0F294A] py-3 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400"
                  >
                    {enviando ? <Loader2 className="h-4 w-4 animate-spin" /> : "Completar registro"}
                  </button>
                </div>
              </form>
            )}
          </>
        ) : (
          <form onSubmit={handleLogin} className="animate-step-enter space-y-4">
            <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">Inicia sesión</h2>

            <input
              type="email"
              required
              autoFocus
              value={emailLogin}
              onChange={(e) => setEmailLogin(e.target.value)}
              placeholder="Correo electrónico"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
            />

            <div className="relative">
              <input
                type={verPassword ? "text" : "password"}
                required
                value={passwordLogin}
                onChange={(e) => setPasswordLogin(e.target.value)}
                placeholder="Contraseña"
                className="w-full rounded-xl border border-slate-200 bg-slate-50/70 py-3 pl-4 pr-11 text-sm text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
              />
              <button
                type="button"
                onClick={() => setVerPassword(!verPassword)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              >
                {verPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>

            <button
              type="submit"
              disabled={enviando}
              className="w-full rounded-xl bg-[#2563EB] py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:bg-slate-300"
            >
              {enviando ? "Entrando..." : "Entrar"}
            </button>
          </form>
        )}

        <div className="mt-6 border-t border-slate-100 pt-4 text-center text-xs text-slate-500">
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