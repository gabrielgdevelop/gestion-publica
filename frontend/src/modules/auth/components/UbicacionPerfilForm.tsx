"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, Loader2, MapPin } from "lucide-react";
import { establecerUsuarioSesion } from "@/core/api/apiClient";
import { CustomSelect } from "@/core/ui/CustomSelect";
import {
  actualizarMiDireccion,
  obtenerEstados,
  obtenerMunicipios,
  obtenerParroquias,
} from "../services/auth.service";
import type { UbicacionItem, UsuarioSesion } from "../types/auth.types";

interface UbicacionPerfilFormProps {
  titulo?: string;
  descripcion?: string;
  embebido?: boolean;
  onGuardado?: (usuario: UsuarioSesion) => void;
}

export function UbicacionPerfilForm({
  titulo = "Registra tu ubicación",
  descripcion = "Indica tu estado, municipio, parroquia y dirección para continuar con los trámites que la requieran.",
  embebido = false,
  onGuardado,
}: UbicacionPerfilFormProps) {
  const [estados, setEstados] = useState<UbicacionItem[]>([]);
  const [municipios, setMunicipios] = useState<UbicacionItem[]>([]);
  const [parroquias, setParroquias] = useState<UbicacionItem[]>([]);

  const [estadoId, setEstadoId] = useState("");
  const [municipioId, setMunicipioId] = useState("");
  const [parroquiaId, setParroquiaId] = useState("");
  const [detalle, setDetalle] = useState("");
  const [puntoReferencia, setPuntoReferencia] = useState("");

  const [cargandoMun, setCargandoMun] = useState(false);
  const [cargandoParr, setCargandoParr] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState(false);
  const detalleInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    obtenerEstados().then(setEstados).catch(() => {});
  }, []);

  const handleEstado = async (id: string) => {
    setEstadoId(id);
    setMunicipioId("");
    setParroquiaId("");
    setMunicipios([]);
    setParroquias([]);
    if (!id) return;
    setCargandoMun(true);
    try {
      const lista = await obtenerMunicipios(id);
      setMunicipios(lista);
    } finally {
      setCargandoMun(false);
    }
  };

  const handleMunicipio = async (id: string) => {
    setMunicipioId(id);
    setParroquiaId("");
    setParroquias([]);
    if (!id) return;
    setCargandoParr(true);
    try {
      const lista = await obtenerParroquias(id);
      setParroquias(lista);
    } finally {
      setCargandoParr(false);
    }
  };

  const handleParroquia = (id: string) => {
    setParroquiaId(id);
    if (id) {
      setTimeout(() => detalleInputRef.current?.focus(), 60);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!parroquiaId || !detalle.trim()) return;
    setError(null);
    setExito(false);
    setGuardando(true);
    try {
      const res = await actualizarMiDireccion({
        parroquia_id: parroquiaId,
        detalle: detalle.trim(),
        punto_referencia: puntoReferencia.trim(),
      });
      establecerUsuarioSesion(res.usuario);
      setExito(true);
      onGuardado?.(res.usuario);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo guardar tu ubicación.");
    } finally {
      setGuardando(false);
    }
  };

  const pasoActual = !estadoId
    ? "estado"
    : !municipioId
      ? "municipio"
      : !parroquiaId
        ? "parroquia"
        : !detalle.trim()
          ? "detalle"
          : "listo";

  const valido = Boolean(parroquiaId) && detalle.trim().length > 0;

  return (
    <form
      onSubmit={handleSubmit}
      className={
        embebido
          ? "space-y-4 pt-2"
          : "space-y-4 rounded-2xl border border-blue-200/80 bg-white p-5 shadow-xs"
      }
    >
      {!embebido && (
        <div className="flex items-start gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB]">
            <MapPin className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-base font-bold text-[#0F294A]">{titulo}</h3>
            <p className="mt-0.5 text-sm text-slate-500">{descripcion}</p>
          </div>
        </div>
      )}

      {error && (
        <p className="rounded-xl bg-red-50 px-3.5 py-2 text-xs font-medium text-red-600">{error}</p>
      )}

      {exito && (
        <p className="flex items-center gap-1.5 rounded-xl bg-emerald-50 px-3.5 py-2 text-xs font-medium text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          Tu ubicación se guardó correctamente.
        </p>
      )}

      <div className="grid gap-3.5 sm:grid-cols-3">
        <div>
          <label className="mb-1.5 flex items-center justify-between text-xs font-semibold text-slate-700">
            <span>1. Estado</span>
            {pasoActual === "estado" && (
              <span className="text-[11px] font-semibold text-[#2563EB]">Elige aquí</span>
            )}
          </label>
          <CustomSelect
            searchable
            highlighted={pasoActual === "estado"}
            ariaLabel="Estado"
            value={estadoId}
            onChange={handleEstado}
            placeholder="Selecciona estado"
            options={estados.map((e) => ({ value: e.id, label: e.nombre }))}
          />
        </div>

        <div>
          <label className="mb-1.5 flex items-center justify-between text-xs font-semibold text-slate-700">
            <span className={!estadoId ? "text-slate-400" : ""}>2. Municipio</span>
            {pasoActual === "municipio" && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#2563EB]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#2563EB]" />
                Habilitado
              </span>
            )}
          </label>
          <CustomSelect
            searchable
            highlighted={pasoActual === "municipio"}
            ariaLabel="Municipio"
            disabled={!estadoId || cargandoMun}
            value={municipioId}
            onChange={handleMunicipio}
            placeholder={cargandoMun ? "Cargando..." : "Selecciona municipio"}
            options={municipios.map((m) => ({ value: m.id, label: m.nombre }))}
          />
        </div>

        <div>
          <label className="mb-1.5 flex items-center justify-between text-xs font-semibold text-slate-700">
            <span className={!municipioId ? "text-slate-400" : ""}>3. Parroquia</span>
            {pasoActual === "parroquia" && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#2563EB]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#2563EB]" />
                Habilitado
              </span>
            )}
          </label>
          <CustomSelect
            searchable
            highlighted={pasoActual === "parroquia"}
            ariaLabel="Parroquia"
            disabled={!municipioId || cargandoParr}
            value={parroquiaId}
            onChange={handleParroquia}
            placeholder={cargandoParr ? "Cargando..." : "Selecciona parroquia"}
            options={parroquias.map((p) => ({ value: p.id, label: p.nombre }))}
          />
        </div>
      </div>

      <div className="grid gap-3.5 sm:grid-cols-2">
        <div>
          <label htmlFor="ubic-detalle" className="mb-1.5 flex items-center justify-between text-xs font-semibold text-slate-700">
            <span className={!parroquiaId ? "text-slate-400" : ""}>4. Dirección exacta</span>
            {pasoActual === "detalle" && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#2563EB]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#2563EB]" />
                Siguiente paso
              </span>
            )}
          </label>
          <input
            ref={detalleInputRef}
            id="ubic-detalle"
            type="text"
            required
            disabled={!parroquiaId}
            value={detalle}
            onChange={(e) => setDetalle(e.target.value)}
            placeholder="Calle, urbanización, edificio o casa"
            className={`h-12 w-full rounded-xl border px-4 text-[15px] outline-none transition ${
              !parroquiaId
                ? "cursor-not-allowed border-slate-200/70 bg-slate-100/70 text-slate-400"
                : pasoActual === "detalle"
                  ? "border-[#2563EB]/70 bg-blue-50/30 text-slate-900 ring-4 ring-blue-500/12 focus:border-[#2563EB] focus:bg-white"
                  : "border-slate-200 bg-slate-50/80 text-slate-900 focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
            }`}
          />
        </div>

        <div>
          <label htmlFor="ubic-ref" className="mb-1.5 block text-xs font-semibold text-slate-700">
            Punto de referencia (opcional)
          </label>
          <input
            id="ubic-ref"
            type="text"
            disabled={!parroquiaId}
            value={puntoReferencia}
            onChange={(e) => setPuntoReferencia(e.target.value)}
            placeholder="Frente a plaza, edificio, etc."
            className="h-12 w-full rounded-xl border border-slate-200 bg-slate-50/80 px-4 text-[15px] text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10 disabled:cursor-not-allowed disabled:bg-slate-100/70 disabled:text-slate-400"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={!valido || guardando}
        className="inline-flex items-center gap-2 rounded-full bg-[#2563EB] px-6 py-2.5 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.26)] transition hover:bg-blue-700 disabled:bg-slate-200 disabled:text-slate-400 disabled:shadow-none"
      >
        {guardando && <Loader2 className="h-4 w-4 animate-spin" />}
        Guardar ubicación
      </button>
    </form>
  );
}
