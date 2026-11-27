"use client";

import { useState } from "react";
import { AlertCircle, ArrowLeft, Camera, CheckCircle2, Loader2 } from "lucide-react";
import { apiFetch } from "@/core/api/apiClient";
import { CustomSelect } from "@/core/ui/CustomSelect";
import type { TipoDocumento, TipoPersona } from "../types/auth.types";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "./authFormStyles";

interface RegistroPasoIdentidadProps {
  tipoPersona: TipoPersona;
  tiposDocAplicables: TipoDocumento[];
  tipoDocId: string;
  numeroDoc: string;
  nombres: string;
  apellidos: string;
  nombreOrganizacion: string;
  firmaPersonal: string;
  fechaNacimiento: string;
  sexo: "M" | "F" | "";
  telefono: string;
  rif: string;
  enviando: boolean;
  valido: boolean;
  onTipoPersonaChange: (value: TipoPersona) => void;
  onTipoDocChange: (value: string) => void;
  onNumeroDocChange: (value: string) => void;
  onNombresChange: (value: string) => void;
  onApellidosChange: (value: string) => void;
  onNombreOrganizacionChange: (value: string) => void;
  onFirmaPersonalChange: (value: string) => void;
  onFechaNacimientoChange: (value: string) => void;
  onSexoChange: (value: "M" | "F") => void;
  onTelefonoChange: (value: string) => void;
  onRifChange: (value: string) => void;
  onOcrVerificadoChange?: (verificado: boolean) => void;
  onVolver: () => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function RegistroPasoIdentidad({
  tipoPersona,
  tiposDocAplicables,
  tipoDocId,
  numeroDoc,
  nombres,
  apellidos,
  nombreOrganizacion,
  firmaPersonal,
  fechaNacimiento,
  sexo,
  telefono,
  rif,
  enviando,
  valido,
  onTipoPersonaChange,
  onTipoDocChange,
  onNumeroDocChange,
  onNombresChange,
  onApellidosChange,
  onNombreOrganizacionChange,
  onFirmaPersonalChange,
  onFechaNacimientoChange,
  onSexoChange,
  onTelefonoChange,
  onRifChange,
  onOcrVerificadoChange,
  onVolver,
  onSubmit,
}: RegistroPasoIdentidadProps) {
  const tipoDocActual = tiposDocAplicables.find((t) => String(t.id) === String(tipoDocId));
  const codigoDoc = tipoDocActual?.codigo || "V";
  const esPasaporte = codigoDoc === "P";
  const esRif = codigoDoc === "J" || codigoDoc === "G";

  const minLen = esRif ? 8 : 6;
  const maxLen = esPasaporte ? 15 : esRif ? 10 : 9;
  const longitudValida = numeroDoc.length >= minLen && numeroDoc.length <= maxLen;
  const requiereOcr = tipoPersona === "NATURAL" && (codigoDoc === "V" || codigoDoc === "E");

  const [verificandoOcr, setVerificandoOcr] = useState(false);
  const [ocrVerificado, setOcrVerificado] = useState(false);
  const [ocrMensaje, setOcrMensaje] = useState<string | null>(null);
  const [ocrError, setOcrError] = useState<string | null>(null);

  const handleNumeroChange = (raw: string) => {
    const limpio = esPasaporte
      ? raw.replace(/[^A-Za-z0-9]/g, "").toUpperCase().slice(0, maxLen)
      : raw.replace(/\D/g, "").slice(0, maxLen);
    onNumeroDocChange(limpio);
    setOcrVerificado(false);
    onOcrVerificadoChange?.(false);
    setOcrMensaje(null);
    setOcrError(null);
  };

  const handleSubirCedulaOcr = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const inputEl = e.currentTarget;
    const archivo = inputEl.files?.[0];
    if (!archivo) return;
    if (!longitudValida) {
      inputEl.value = "";
      setOcrError(`Primero ingresa tu cédula completa (${minLen} a ${maxLen} dígitos).`);
      return;
    }

    setVerificandoOcr(true);
    setOcrError(null);
    setOcrMensaje(null);
    setOcrVerificado(false);

    try {
      const formData = new FormData();
      formData.append("imagen", archivo);
      formData.append("numero_documento", numeroDoc);

      const res = await apiFetch<{ ok: boolean; ocr: { confianza: number; motivo: string } }>(
        "/auth/verificar-cedula-ocr/",
        {
          method: "POST",
          body: formData,
        }
      );
      if (res.ok) {
        setOcrVerificado(true);
        onOcrVerificadoChange?.(true);
        setOcrMensaje(
          `Cédula ${codigoDoc}-${numeroDoc} verificada`
        );
      }
    } catch (err: unknown) {
      setOcrVerificado(false);
      onOcrVerificadoChange?.(false);
      setOcrError(
        err instanceof Error
          ? err.message
          : "La imagen de tu cédula no coincide con el número ingresado. Registro rechazado."
      );
    } finally {
      inputEl.value = "";
      setVerificandoOcr(false);
    }
  };

  const puedeEnviar = valido && longitudValida && (!requiereOcr || ocrVerificado);

  return (
    <form onSubmit={onSubmit} className="animate-step-enter space-y-4">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-[#0F294A]">
          Identidad y documento
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          Validamos tu número de cédula con verificación OCR local antes de emitir tu cuenta.
        </p>
      </div>

      <div className="grid grid-cols-2 rounded-xl bg-slate-100 p-1">
        <button
          type="button"
          onClick={() => onTipoPersonaChange("NATURAL")}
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
          onClick={() => onTipoPersonaChange("ORGANIZACION")}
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
        <div className="flex items-center justify-between">
          <label htmlFor="reg-doc" className={AUTH_LABEL_CLASS}>
            Documento de identidad
          </label>
          <span
            className={`text-[11px] font-medium ${
              numeroDoc.length === 0
                ? "text-slate-400"
                : longitudValida
                  ? "text-emerald-600"
                  : "text-amber-600"
            }`}
          >
            {longitudValida
              ? "Formato válido"
              : `Mínimo ${minLen} ${esPasaporte ? "caracteres" : "dígitos"}`}
          </span>
        </div>
        <div className="flex items-center gap-2.5">
          <CustomSelect
            className="w-24 shrink-0"
            ariaLabel="Tipo de documento"
            value={String(tipoDocId)}
            onChange={(val) => {
              onTipoDocChange(val);
              setOcrVerificado(false);
              setOcrError(null);
            }}
            placeholder="Tipo"
            options={tiposDocAplicables.map((t) => ({
              value: String(t.id),
              label: t.codigo,
              sublabel: t.nombre,
            }))}
          />
          <input
            id="reg-doc"
            type="text"
            required
            minLength={minLen}
            maxLength={maxLen}
            inputMode={esPasaporte ? "text" : "numeric"}
            value={numeroDoc}
            onChange={(e) => handleNumeroChange(e.target.value)}
            placeholder={`Ej. ${esRif ? "401234567" : "25481920"}`}
            className={`${AUTH_INPUT_CLASS} font-mono`}
          />
        </div>
        {numeroDoc.length > 0 && !longitudValida && (
          <p className="mt-1 text-xs font-medium text-rose-600">
            El número de documento debe tener entre {minLen} y {maxLen}{" "}
            {esPasaporte ? "caracteres" : "dígitos"}.
          </p>
        )}
      </div>

      {/* Verificación OCR local de Cédula (OpenCV + Tesseract) */}
      {requiereOcr && (
        <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-3.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#0F294A]">
              <Camera className="h-4 w-4 text-[#1D4ED8]" />
              Foto de tu cédula
            </div>
            <label className="cursor-pointer rounded-lg bg-[#0F294A] px-3 py-1.5 text-[11px] font-semibold text-white transition hover:bg-[#163A66]">
              {verificandoOcr ? "Analizando..." : ocrVerificado ? "Cambiar foto" : "Subir foto"}
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={handleSubirCedulaOcr}
                disabled={verificandoOcr}
                className="hidden"
              />
            </label>
          </div>
          {verificandoOcr && (
            <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-600">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-[#1D4ED8]" />
              Verificando coincidencia con OpenCV + Tesseract...
            </p>
          )}
          {ocrMensaje && (
            <p className="mt-2 flex items-center gap-1.5 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              {ocrMensaje}
            </p>
          )}
          {ocrError && (
            <p className="mt-2 flex items-start gap-1.5 text-xs font-medium text-rose-700">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              {ocrError}
            </p>
          )}
        </div>
      )}

      {tipoPersona === "NATURAL" ? (
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="reg-nombres" className={AUTH_LABEL_CLASS}>
                Nombres
              </label>
              <input
                id="reg-nombres"
                type="text"
                required
                value={nombres}
                onChange={(e) => onNombresChange(e.target.value)}
                placeholder="Tus nombres"
                className={AUTH_INPUT_CLASS}
              />
            </div>
            <div>
              <label htmlFor="reg-apellidos" className={AUTH_LABEL_CLASS}>
                Apellidos
              </label>
              <input
                id="reg-apellidos"
                type="text"
                required
                value={apellidos}
                onChange={(e) => onApellidosChange(e.target.value)}
                placeholder="Tus apellidos"
                className={AUTH_INPUT_CLASS}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-fecha-nac" className={AUTH_LABEL_CLASS}>
                Fecha de nacimiento
              </label>
              <input
                id="reg-fecha-nac"
                type="date"
                required
                max={new Date().toISOString().split("T")[0]}
                min="1915-01-01"
                value={fechaNacimiento}
                onChange={(e) => onFechaNacimientoChange(e.target.value)}
                className={AUTH_INPUT_CLASS}
              />
            </div>
            <div>
              <span className={AUTH_LABEL_CLASS}>Sexo</span>
              <div className="grid h-12 grid-cols-2 gap-1.5 rounded-xl bg-slate-100 p-1">
                {(
                  [
                    ["M", "Masculino"],
                    ["F", "Femenino"],
                  ] as const
                ).map(([cod, label]) => (
                  <button
                    key={cod}
                    type="button"
                    onClick={() => onSexoChange(cod)}
                    className={`rounded-lg text-xs font-semibold transition ${
                      sexo === cod
                        ? "bg-white text-[#0F294A] shadow-xs"
                        : "text-slate-500 hover:text-slate-700"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-tel" className={AUTH_LABEL_CLASS}>
                Teléfono (opcional)
              </label>
              <input
                id="reg-tel"
                type="tel"
                value={telefono}
                onChange={(e) => onTelefonoChange(e.target.value)}
                placeholder="0414-1234567"
                className={AUTH_INPUT_CLASS}
              />
            </div>
            <div>
              <label htmlFor="reg-rif" className={AUTH_LABEL_CLASS}>
                RIF (opcional)
              </label>
              <input
                id="reg-rif"
                type="text"
                value={rif}
                onChange={(e) => onRifChange(e.target.value.toUpperCase())}
                placeholder="V-12345678-0"
                className={`${AUTH_INPUT_CLASS} font-mono`}
              />
            </div>
          </div>
          <p className="text-[11px] leading-snug text-slate-500">
            Tu fecha de nacimiento y sexo nos permiten armar tu historial jurídico según tu edad (cédula, RIF, prioridad adulto mayor).
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          <div>
            <label htmlFor="reg-org" className={AUTH_LABEL_CLASS}>
              Nombre de la organización
            </label>
            <input
              id="reg-org"
              type="text"
              required
              value={nombreOrganizacion}
              onChange={(e) => onNombreOrganizacionChange(e.target.value)}
              placeholder="Razón social"
              className={AUTH_INPUT_CLASS}
            />
          </div>
          <div>
            <label htmlFor="reg-firma" className={AUTH_LABEL_CLASS}>
              Firma personal o comercial
            </label>
            <input
              id="reg-firma"
              type="text"
              required
              value={firmaPersonal}
              onChange={(e) => onFirmaPersonalChange(e.target.value)}
              placeholder="Nombre comercial"
              className={AUTH_INPUT_CLASS}
            />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-tel-org" className={AUTH_LABEL_CLASS}>
                Teléfono (opcional)
              </label>
              <input
                id="reg-tel-org"
                type="tel"
                value={telefono}
                onChange={(e) => onTelefonoChange(e.target.value)}
                placeholder="0212-1234567"
                className={AUTH_INPUT_CLASS}
              />
            </div>
            <div>
              <label htmlFor="reg-rif-org" className={AUTH_LABEL_CLASS}>
                RIF jurídico (opcional)
              </label>
              <input
                id="reg-rif-org"
                type="text"
                value={rif}
                onChange={(e) => onRifChange(e.target.value.toUpperCase())}
                placeholder="J-40123456-7"
                className={`${AUTH_INPUT_CLASS} font-mono`}
              />
            </div>
          </div>
        </div>
      )}

      <div className="flex gap-2.5 pt-2">
        <button
          type="button"
          onClick={onVolver}
          aria-label="Volver al paso anterior"
          className="rounded-xl border border-slate-200 px-4 py-3 text-slate-600 transition hover:bg-slate-50"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>
        <button
          type="submit"
          disabled={enviando || !puedeEnviar}
          className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-[#0F294A] py-3.5 text-[15px] font-semibold text-white transition hover:bg-[#163A66] disabled:bg-slate-200 disabled:text-slate-400"
        >
          {enviando ? <Loader2 className="h-4 w-4 animate-spin" /> : "Enviar código"}
        </button>
      </div>
    </form>
  );
}
