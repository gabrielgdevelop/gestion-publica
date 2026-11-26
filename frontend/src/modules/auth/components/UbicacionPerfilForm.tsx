"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, MapPin } from "lucide-react";
import { actualizarUsuarioGuardado } from "@/core/api/apiClient";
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
  onGuardado?: (usuario: UsuarioSesion) => void;
}

export function UbicacionPerfilForm({
  titulo = "Registra tu ubicación",
  descripcion = "Indica tu estado, municipio, parroquia y dirección para continuar con los trámites que la requieran.",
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

  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState(false);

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
    const lista = await obtenerMunicipios(id);
    setMunicipios(lista);
  };

  const handleMunicipio = async (id: string) => {
    setMunicipioId(id);
    setParroquiaId("");
    setParroquias([]);
    if (!id) return;
    const lista = await obtenerParroquias(id);
    setParroquias(lista);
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
      actualizarUsuarioGuardado(res.usuario);
      setExito(true);
      onGuardado?.(res.usuario);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo guardar tu ubicación.");
    } finally {
      setGuardando(false);
    }
  };

  const valido = Boolean(parroquiaId) && detalle.trim().length > 0;

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-blue-200/80 bg-white p-5 shadow-xs space-y-4"
    >
      <div className="flex items-start gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB]">
          <MapPin className="h-4 w-4" />
        </div>
        <div>
          <h3 className="text-base font-bold text-[#0F294A]">{titulo}</h3>
          <p className="mt-0.5 text-sm text-slate-500">{descripcion}</p>
        </div>
      </div>

      {error && (
        <p className="rounded-xl bg-red-50 px-3.5 py-2 text-xs font-medium text-red-600">{error}</p>
      )}

      {exito && (
        <p className="flex items-center gap-1.5 rounded-xl bg-emerald-50 px-3.5 py-2 text-xs font-medium text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          Tu ubicación se guardó correctamente.
        </p>
      )}

      <div className="grid gap-3 sm:grid-cols-3">
        <CustomSelect
          searchable
          ariaLabel="Estado"
          value={estadoId}
          onChange={handleEstado}
          placeholder="Estado"
          options={estados.map((e) => ({ value: e.id, label: e.nombre }))}
        />
        <CustomSelect
          searchable
          ariaLabel="Municipio"
          disabled={!estadoId}
          value={municipioId}
          onChange={handleMunicipio}
          placeholder="Municipio"
          options={municipios.map((m) => ({ value: m.id, label: m.nombre }))}
        />
        <CustomSelect
          searchable
          ariaLabel="Parroquia"
          disabled={!municipioId}
          value={parroquiaId}
          onChange={setParroquiaId}
          placeholder="Parroquia"
          options={parroquias.map((p) => ({ value: p.id, label: p.nombre }))}
        />
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <input
          type="text"
          required
          value={detalle}
          onChange={(e) => setDetalle(e.target.value)}
          placeholder="Dirección (calle, urbanización, edificio o casa)"
          className="w-full rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
        />
        <input
          type="text"
          value={puntoReferencia}
          onChange={(e) => setPuntoReferencia(e.target.value)}
          placeholder="Punto de referencia (opcional)"
          className="w-full rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
        />
      </div>

      <button
        type="submit"
        disabled={!valido || guardando}
        className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400"
      >
        {guardando && <Loader2 className="h-4 w-4 animate-spin" />}
        Guardar ubicación
      </button>
    </form>
  );
}
