"use client";

import { useEffect, useState } from "react";
import { Building, Home, Loader2, MapPin, Plus } from "lucide-react";
import {
  obtenerEstados,
  obtenerMunicipios,
  obtenerParroquias,
} from "@/modules/auth/services/auth.service";
import type { UbicacionItem } from "@/modules/auth/types/auth.types";
import {
  obtenerMisInmuebles,
  registrarInmueble,
} from "@/modules/motor-reglas/services/tramiteDetalle.service";
import type { Inmueble, TipoInmueble } from "@/modules/motor-reglas/types/reglas.types";

interface InmuebleSelectorProps {
  autenticado: boolean;
  inmuebleIdSeleccionado: string;
  onSeleccionar: (id: string) => void;
  onSolicitarLogin: () => void;
}

export function InmuebleSelector({
  autenticado,
  inmuebleIdSeleccionado,
  onSeleccionar,
  onSolicitarLogin,
}: InmuebleSelectorProps) {
  const [inmuebles, setInmuebles] = useState<Inmueble[]>([]);
  const [cargando, setCargando] = useState(false);
  const [mostrarForm, setMostrarForm] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [estados, setEstados] = useState<UbicacionItem[]>([]);
  const [municipios, setMunicipios] = useState<UbicacionItem[]>([]);
  const [parroquias, setParroquias] = useState<UbicacionItem[]>([]);

  const [estadoId, setEstadoId] = useState("");
  const [municipioId, setMunicipioId] = useState("");
  const [parroquiaId, setParroquiaId] = useState("");
  const [detalleDireccion, setDetalleDireccion] = useState("");
  const [tipoInmueble, setTipoInmueble] = useState<TipoInmueble>("VIVIENDA");
  const [fichaCatastral, setFichaCatastral] = useState("");
  const [matriculaRegistral, setMatriculaRegistral] = useState("");
  const [areaTerreno, setAreaTerreno] = useState("");
  const [areaConstruccion, setAreaConstruccion] = useState("");

  useEffect(() => {
    if (!autenticado) return;
    setCargando(true);
    obtenerMisInmuebles()
      .then((lista) => {
        setInmuebles(lista);
        if (lista.length > 0 && !inmuebleIdSeleccionado) {
          onSeleccionar(lista[0].id);
        }
      })
      .catch(() => {})
      .finally(() => setCargando(false));
  }, [autenticado, inmuebleIdSeleccionado, onSeleccionar]);

  useEffect(() => {
    if (!mostrarForm || estados.length > 0) return;
    obtenerEstados().then(setEstados).catch(() => {});
  }, [mostrarForm, estados.length]);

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

  const handleRegistrar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!parroquiaId || !detalleDireccion.trim()) return;
    setError(null);
    setGuardando(true);
    try {
      const nuevo = await registrarInmueble({
        parroquia_id: parroquiaId,
        detalle_direccion: detalleDireccion.trim(),
        tipo_inmueble: tipoInmueble,
        ficha_catastral: fichaCatastral.trim() || undefined,
        matricula_registral: matriculaRegistral.trim() || undefined,
        area_terreno_m2: areaTerreno ? Number(areaTerreno) : null,
        area_construccion_m2: areaConstruccion ? Number(areaConstruccion) : null,
      });
      setInmuebles((prev) => [nuevo, ...prev]);
      onSeleccionar(nuevo.id);
      setMostrarForm(false);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo registrar el inmueble.");
    } finally {
      setGuardando(false);
    }
  };

  if (!autenticado) {
    return (
      <div className="rounded-2xl border border-indigo-200 bg-indigo-50/60 p-5">
        <div className="flex items-start gap-3">
          <Home className="mt-0.5 h-5 w-5 text-indigo-700" />
          <div>
            <h3 className="text-sm font-bold text-[#0F294A]">
              Este trámite requiere un inmueble asociado
            </h3>
            <p className="mt-1 text-xs text-slate-600">
              Inicia sesión para elegir un inmueble ya registrado en tu perfil o agregar uno nuevo con su ficha catastral y matrícula registral.
            </p>
            <button
              type="button"
              onClick={onSolicitarLogin}
              className="mt-3 rounded-lg bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-blue-700"
            >
              Iniciar sesión para seleccionar inmueble
            </button>
          </div>
        </div>
      </div>
    );
  }

  const inputClass =
    "w-full rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white";

  return (
    <div className="rounded-2xl border border-indigo-200/80 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Building className="h-4 w-4 text-indigo-600" />
          <h3 className="text-sm font-bold text-[#0F294A]">
            Inmueble objeto del trámite (3FN)
          </h3>
        </div>
        <button
          type="button"
          onClick={() => setMostrarForm((v) => !v)}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-[#2563EB] transition hover:bg-blue-50"
        >
          <Plus className="h-3.5 w-3.5" />
          {mostrarForm ? "Cancelar" : "Registrar inmueble"}
        </button>
      </div>

      {cargando ? (
        <div className="mt-4 flex items-center gap-2 text-xs text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          Cargando tus inmuebles registrados...
        </div>
      ) : inmuebles.length > 0 ? (
        <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
          {inmuebles.map((inm) => {
            const seleccionado = inm.id === inmuebleIdSeleccionado;
            return (
              <button
                key={inm.id}
                type="button"
                onClick={() => onSeleccionar(inm.id)}
                className={`rounded-xl border p-3.5 text-left transition ${
                  seleccionado
                    ? "border-[#2563EB] bg-blue-50/60 ring-2 ring-blue-500/15"
                    : "border-slate-200 bg-slate-50/50 hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[#0F294A]">
                    {inm.tipo_inmueble.replaceAll("_", " ")}
                  </span>
                  {inm.ficha_catastral && (
                    <span className="font-mono text-[10px] font-semibold text-indigo-700">
                      {inm.ficha_catastral}
                    </span>
                  )}
                </div>
                <p className="mt-1 flex items-center gap-1 text-[11px] text-slate-600">
                  <MapPin className="h-3 w-3 shrink-0 text-slate-400" />
                  {inm.direccion.parroquia}, {inm.direccion.municipio} ({inm.direccion.estado})
                </p>
                <p className="mt-0.5 truncate text-[11px] text-slate-500">
                  {inm.direccion.detalle}
                </p>
              </button>
            );
          })}
        </div>
      ) : (
        <p className="mt-3 text-xs text-slate-500">
          Aún no tienes inmuebles registrados. Haz clic en «Registrar inmueble» para asociar uno.
        </p>
      )}

      {mostrarForm && (
        <form onSubmit={handleRegistrar} className="mt-4 space-y-3 border-t border-slate-100 pt-4">
          {error && (
            <p className="rounded-lg bg-red-50 px-3 py-2 text-xs font-medium text-red-600">
              {error}
            </p>
          )}
          <div className="grid gap-2 sm:grid-cols-2">
            <select
              value={tipoInmueble}
              onChange={(e) => setTipoInmueble(e.target.value as TipoInmueble)}
              className={inputClass}
            >
              <option value="VIVIENDA">Vivienda</option>
              <option value="LOCAL_COMERCIAL">Local Comercial</option>
              <option value="OFICINA">Oficina</option>
              <option value="TERRENO">Terreno</option>
            </select>
            <input
              type="text"
              value={fichaCatastral}
              onChange={(e) => setFichaCatastral(e.target.value)}
              placeholder="Ficha Catastral (ej. CAT-BOL-CAR-2026-0099)"
              className={inputClass}
            />
          </div>

          <div className="grid gap-2 sm:grid-cols-3">
            <input
              type="text"
              value={matriculaRegistral}
              onChange={(e) => setMatriculaRegistral(e.target.value)}
              placeholder="Matrícula registral"
              className={inputClass}
            />
            <input
              type="number"
              step="0.01"
              value={areaTerreno}
              onChange={(e) => setAreaTerreno(e.target.value)}
              placeholder="Área terreno (m²)"
              className={inputClass}
            />
            <input
              type="number"
              step="0.01"
              value={areaConstruccion}
              onChange={(e) => setAreaConstruccion(e.target.value)}
              placeholder="Área construcción (m²)"
              className={inputClass}
            />
          </div>

          <div className="grid gap-2 sm:grid-cols-3">
            <select
              required
              value={estadoId}
              onChange={(e) => handleEstado(e.target.value)}
              className={inputClass}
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
              onChange={(e) => handleMunicipio(e.target.value)}
              className={inputClass}
            >
              <option value="">Municipio</option>
              {municipios.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.nombre}
                </option>
              ))}
            </select>
            <select
              required
              disabled={!municipioId}
              value={parroquiaId}
              onChange={(e) => setParroquiaId(e.target.value)}
              className={inputClass}
            >
              <option value="">Parroquia</option>
              {parroquias.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nombre}
                </option>
              ))}
            </select>
          </div>

          <input
            type="text"
            required
            value={detalleDireccion}
            onChange={(e) => setDetalleDireccion(e.target.value)}
            placeholder="Dirección exacta del inmueble (urb., calle, parcela, edificio)"
            className={inputClass}
          />

          <button
            type="submit"
            disabled={guardando}
            className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
          >
            {guardando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            Guardar inmueble y seleccionar
          </button>
        </form>
      )}
    </div>
  );
}
