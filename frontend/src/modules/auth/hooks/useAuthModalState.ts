"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  SESION_EVENTO,
  establecerUsuarioSesion,
  obtenerUsuarioActual,
} from "@/core/api/apiClient";
import {
  confirmarRegistroCiudadano,
  iniciarRegistroCiudadano,
  iniciarSesionPorCorreo,
  obtenerTiposDocumento,
} from "../services/auth.service";
import type { TipoDocumento, TipoPersona, UsuarioSesion } from "../types/auth.types";

export function useAuthModalState(
  abierto: boolean,
  onAutenticado: (usuario: UsuarioSesion) => void
) {
  const [modo, setModo] = useState<
    "registro" | "login" | "recuperar_clave" | "recuperar_cuenta"
  >("login");
  const [mensajeExitoLogin, setMensajeExitoLogin] = useState<string | null>(null);
  const [paso, setPaso] = useState<1 | 2 | 3>(1);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [verPassword, setVerPassword] = useState(false);

  const [tipoPersona, setTipoPersona] = useState<TipoPersona>("NATURAL");
  const [tiposDoc, setTiposDoc] = useState<TipoDocumento[]>([]);
  const [tipoDocId, setTipoDocId] = useState("");
  const [numeroDoc, setNumeroDoc] = useState("");
  const [nombres, setNombres] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [nombreOrganizacion, setNombreOrganizacion] = useState("");
  const [firmaPersonal, setFirmaPersonal] = useState("");
  const [fechaNacimiento, setFechaNacimiento] = useState("");
  const [sexo, setSexo] = useState<"M" | "F" | "">("");
  const [telefono, setTelefono] = useState("");
  const [rif, setRif] = useState("");
  const [ocrVerificado, setOcrVerificado] = useState(false);

  const [digitos, setDigitos] = useState<string[]>(["", "", "", "", "", ""]);
  const inputsOtpRef = useRef<(HTMLInputElement | null)[]>([]);

  const [emailLogin, setEmailLogin] = useState("");
  const [passwordLogin, setPasswordLogin] = useState("");

  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [avisoReenvio, setAvisoReenvio] = useState<string | null>(null);

  const reiniciarEstado = useCallback(() => {
    setModo("login");
    setPaso(1);
    setEmail("");
    setPassword("");
    setVerPassword(false);
    setTipoPersona("NATURAL");
    setNumeroDoc("");
    setNombres("");
    setApellidos("");
    setNombreOrganizacion("");
    setFirmaPersonal("");
    setFechaNacimiento("");
    setSexo("");
    setTelefono("");
    setRif("");
    setOcrVerificado(false);
    setDigitos(["", "", "", "", "", ""]);
    setEmailLogin("");
    setPasswordLogin("");
    setEnviando(false);
    setError(null);
    setAvisoReenvio(null);
    setMensajeExitoLogin(null);
  }, []);

  useEffect(() => {
    if (!abierto) {
      reiniciarEstado();
    }
  }, [abierto, reiniciarEstado]);

  useEffect(() => {
    const onCambioSesion = () => {
      if (!obtenerUsuarioActual()) {
        reiniciarEstado();
      }
    };
    window.addEventListener(SESION_EVENTO, onCambioSesion);
    return () => window.removeEventListener(SESION_EVENTO, onCambioSesion);
  }, [reiniciarEstado]);

  useEffect(() => {
    if (!abierto || tiposDoc.length > 0) return;
    obtenerTiposDocumento()
      .then(setTiposDoc)
      .catch((err) => setError(err.message));
  }, [abierto, tiposDoc.length]);

  const tiposDocAplicables = useMemo(
    () =>
      tiposDoc.filter(
        (t) => !t.aplica_a || t.aplica_a === "AMBOS" || t.aplica_a === tipoPersona
      ),
    [tiposDoc, tipoPersona]
  );

  useEffect(() => {
    if (tiposDocAplicables.length === 0) return;
    if (!tiposDocAplicables.some((t) => String(t.id) === String(tipoDocId))) {
      setTipoDocId(String(tiposDocAplicables[0].id));
    }
  }, [tiposDocAplicables, tipoDocId]);

  const emailValido = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
  const passwordValida = password.length >= 8;
  const paso2Valido =
    Boolean(tipoDocId) &&
    numeroDoc.length >= 6 &&
    (tipoPersona === "NATURAL"
      ? nombres.trim().length > 0 &&
        apellidos.trim().length > 0 &&
        Boolean(fechaNacimiento) &&
        (sexo === "M" || sexo === "F")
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
        fecha_nacimiento: tipoPersona === "NATURAL" ? fechaNacimiento || null : null,
        sexo: tipoPersona === "NATURAL" ? sexo : "",
        telefono: telefono.trim(),
        rif: rif.trim().toUpperCase(),
        identidad_verificada_ocr: ocrVerificado,
      });
      setDigitos(["", "", "", "", "", ""]);
      setPaso(3);
      if (esReenvio) setAvisoReenvio("Hemos enviado un nuevo código a tu correo.");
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
      establecerUsuarioSesion(res.usuario);
      reiniciarEstado();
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
      establecerUsuarioSesion(res.usuario);
      reiniciarEstado();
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

  return {
    modo,
    setModo,
    paso,
    setPaso,
    email,
    setEmail,
    password,
    setPassword,
    verPassword,
    setVerPassword,
    tipoPersona,
    setTipoPersona,
    tiposDocAplicables,
    tipoDocId,
    setTipoDocId,
    numeroDoc,
    setNumeroDoc,
    nombres,
    setNombres,
    apellidos,
    setApellidos,
    nombreOrganizacion,
    setNombreOrganizacion,
    firmaPersonal,
    setFirmaPersonal,
    fechaNacimiento,
    setFechaNacimiento,
    sexo,
    setSexo,
    telefono,
    setTelefono,
    rif,
    setRif,
    ocrVerificado,
    setOcrVerificado,
    digitos,
    inputsOtpRef,
    emailLogin,
    setEmailLogin,
    passwordLogin,
    setPasswordLogin,
    enviando,
    error,
    setError,
    mensajeExitoLogin,
    setMensajeExitoLogin,
    avisoReenvio,
    emailValido,
    passwordValida,
    paso2Valido,
    enviarCodigoRegistro,
    handlePaso3,
    handleLogin,
    handleCambioDigito,
    handlePegarCodigo,
  };
}
