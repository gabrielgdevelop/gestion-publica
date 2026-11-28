"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2, MapPin, User } from "lucide-react";
import { establecerUsuarioSesion } from "@/core/api/apiClient";
import { AUTH_INPUT_CLASS, AUTH_LABEL_CLASS } from "@/modules/auth/components/authFormStyles";
import { UbicacionPerfilForm } from "@/modules/auth/components/UbicacionPerfilForm";
import { actualizarMiPerfil } from "@/modules/auth/services/auth.service";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";

interface CuentaInfoPersonalPanelProps {
  usuario: UsuarioSesion;
  onUsuarioActualizado: (usuario: UsuarioSesion) => void;
}

export function CuentaInfoPersonalPanel({
  usuario,
  onUsuarioActualizado,
}: CuentaInfoPersonalPanelProps) {
  const router = useRouter();
  const [nombres, setNombres] = useState(usuario.nombres || "");
  const [apellidos, setApellidos] = useState(usuario.apellidos || "");
  const [nombreOrg, setNombreOrg] = useState(usuario.nombre_organizacion || "");
  const [firmaPersonal, setFirmaPersonal] = useState(usuario.firma_personal || "");
  const [telefono, setTelefono] = useState(usuario.telefono || "");
  const [fechaNacimiento, setFechaNacimiento] = useState(usuario.fecha_nacimiento || "");
  const [sexo, setSexo] = useState<"M" | "F" | "">(usuario.sexo || "");
  const [rif, setRif] = useState(usuario.rif || "");

  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [editandoUbicacion, setEditandoUbicacion] = useState(!usuario.direccion);

  const handleGuardarDatos = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setExito(null);
    setGuardando(true);
    try {
      const res = await actualizarMiPerfil(
        usuario.tipo_persona === "NATURAL"
          ? {
              nombres: nombres.trim(),
              apellidos: apellidos.trim(),
              telefono: telefono.trim(),
              fecha_nacimiento: fechaNacimiento || null,
              sexo,
              rif: rif.trim().toUpperCase(),
            }
          : {
              nombre_organizacion: nombreOrg.trim(),
              firma_personal: firmaPersonal.trim(),
              telefono: telefono.trim(),
              rif: rif.trim().toUpperCase(),
            }
      );
      establecerUsuarioSesion(res.usuario);
      onUsuarioActualizado(res.usuario);
      setExito("Tu información personal fue actualizada.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudieron guardar los cambios.");
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="animate-step-enter space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#0F294A]">Información personal</h1>
        <p className="mt-1 text-sm text-slate-500">
          Administra tus datos de identidad, contacto y ubicación de referencia.
        </p>
      </div>

      {/* Datos básicos del titular */}
      <form
        onSubmit={handleGuardarDatos}
        className="space-y-4 rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs"
      >
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB]/10 text-[#2563EB]">
            <User className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#0F294A]">Datos del titular</h2>
            <p className="text-xs text-slate-500">
              Documento verificado:{" "}
              <span className="font-mono font-semibold text-[#0F294A]">
                {usuario.tipo_documento.codigo}-{usuario.numero_documento}
              </span>
            </p>
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-600">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {error}
          </div>
        )}
        {exito && (
          <div className="flex items-center gap-2 rounded-xl bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-700">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            {exito}
          </div>
        )}

        {usuario.tipo_persona === "NATURAL" ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="perfil-nombres" className={AUTH_LABEL_CLASS}>
                Nombres
              </label>
              <input
                id="perfil-nombres"
                type="text"
                required
                value={nombres}
                onChange={(e) => setNombres(e.target.value)}
                className={AUTH_INPUT_CLASS}
              />
            </div>
            <div>
              <label htmlFor="perfil-apellidos" className={AUTH_LABEL_CLASS}>
                Apellidos
              </label>
              <input
                id="perfil-apellidos"
                type="text"
                required
                value={apellidos}
                onChange={(e) => setApellidos(e.target.value)}
                className={AUTH_INPUT_CLASS}
              />
            </div>
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="perfil-org" className={AUTH_LABEL_CLASS}>
                Razón social
              </label>
              <input
                id="perfil-org"
                type="text"
                required
                value={nombreOrg}
                onChange={(e) => setNombreOrg(e.target.value)}
                className={AUTH_INPUT_CLASS}
              />
            </div>
            <div>
              <label htmlFor="perfil-firma" className={AUTH_LABEL_CLASS}>
                Firma personal o comercial
              </label>
              <input
                id="perfil-firma"
                type="text"
                required
                value={firmaPersonal}
                onChange={(e) => setFirmaPersonal(e.target.value)}
                className={AUTH_INPUT_CLASS}
              />
            </div>
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="perfil-tel" className={AUTH_LABEL_CLASS}>
              Teléfono de contacto (opcional)
            </label>
            <input
              id="perfil-tel"
              type="tel"
              value={telefono}
              onChange={(e) => setTelefono(e.target.value)}
              placeholder="Ej. 0414-1234567"
              className={AUTH_INPUT_CLASS}
            />
          </div>
          <div>
            <label htmlFor="perfil-rif" className={AUTH_LABEL_CLASS}>
              RIF (opcional)
            </label>
            <input
              id="perfil-rif"
              type="text"
              value={rif}
              onChange={(e) => setRif(e.target.value.toUpperCase())}
              placeholder={usuario.tipo_persona === "NATURAL" ? "Ej. V-20111222-0" : "Ej. J-40123456-7"}
              className={`${AUTH_INPUT_CLASS} font-mono`}
            />
          </div>
        </div>

        {usuario.tipo_persona === "NATURAL" && (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="perfil-fecha-nac" className={AUTH_LABEL_CLASS}>
                Fecha de nacimiento
              </label>
              <input
                id="perfil-fecha-nac"
                type="date"
                max={new Date().toISOString().split("T")[0]}
                min="1915-01-01"
                value={fechaNacimiento}
                onChange={(e) => setFechaNacimiento(e.target.value)}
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
                    onClick={() => setSexo(cod)}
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
        )}

        <div className="pt-1">
          <button
            type="submit"
            disabled={guardando}
            className="inline-flex items-center gap-2 rounded-full bg-[#2563EB] px-5 py-2.5 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.26)] transition hover:bg-blue-700 disabled:opacity-50"
          >
            {guardando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            Guardar cambios
          </button>
        </div>
      </form>

      {/* Ubicación integrada dentro de Información personal */}
      <section className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-100 text-[#0F294A]">
              <MapPin className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-[#0F294A]">Dirección y ubicación</h2>
              {usuario.direccion ? (
                <p className="text-xs text-slate-600">
                  {usuario.direccion.detalle}, {usuario.direccion.parroquia},{" "}
                  {usuario.direccion.municipio} ({usuario.direccion.estado})
                </p>
              ) : (
                <p className="text-xs text-slate-500">
                  Útil para asignarte la sede más cercana cuando agendes una cita presencial.
                </p>
              )}
            </div>
          </div>
          {usuario.direccion && (
            <button
              type="button"
              onClick={() => setEditandoUbicacion((v) => !v)}
              className="rounded-full border border-slate-200 px-3.5 py-1.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
            >
              {editandoUbicacion ? "Cancelar" : "Cambiar dirección"}
            </button>
          )}
        </div>

        {editandoUbicacion && (
          <div className="mt-4 border-t border-slate-100 pt-4">
            <UbicacionPerfilForm
              embebido
              onGuardado={(u) => {
                onUsuarioActualizado(u);
                setEditandoUbicacion(false);
                if (typeof window !== "undefined") {
                  const nextUrl = new URLSearchParams(window.location.search).get("next");
                  if (nextUrl && nextUrl.startsWith("/")) {
                    router.push(nextUrl);
                  }
                }
              }}
            />
          </div>
        )}
      </section>
    </div>
  );
}
