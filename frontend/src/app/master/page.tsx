"use client";

import { useEffect, useState } from "react";
import { Building2, GitBranch, Landmark, PlusCircle, ShieldAlert } from "lucide-react";
import { apiAuthFetch } from "@/core/api/apiClient";

interface InstItem {
  id: number;
  siglas: string;
  nombre: string;
  creado_por_master: boolean;
}

interface DagArista {
  id: number;
  tramite_origen__slug: string;
  tramite_origen__titulo: string;
  tramite_prerrequisito__slug: string;
  tramite_prerrequisito__titulo: string;
  descripcion: string;
}

export default function MasterGobernanzaPage() {
  const [instituciones, setInstituciones] = useState<InstItem[]>([]);
  const [aristas, setAristas] = useState<DagArista[]>([]);
  const [siglas, setSiglas] = useState("MINIA");
  const [nombre, setNombre] = useState("Ministerio del Poder Popular para la Inteligencia Artificial");
  const [origenSlug, setOrigenSlug] = useState("renovacion-cedula-identidad");
  const [preSlug, setPreSlug] = useState("emision-pasaporte-ordinario");
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cargar = async () => {
    setError(null);
    try {
      const [resInst, resDag] = await Promise.all([
        apiAuthFetch<{ instituciones: InstItem[] }>("/tramites/master/instituciones/"),
        apiAuthFetch<{ aristas: DagArista[] }>("/tramites/master/dag/"),
      ]);
      setInstituciones(resInst.instituciones || []);
      setAristas(resDag.aristas || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Acceso exclusivo para MINISTRO_MASTER.");
    }
  };

  useEffect(() => {
    let activo = true;
    Promise.all([
      apiAuthFetch<{ instituciones: InstItem[] }>("/tramites/master/instituciones/"),
      apiAuthFetch<{ aristas: DagArista[] }>("/tramites/master/dag/"),
    ])
      .then(([resInst, resDag]) => {
        if (!activo) return;
        setInstituciones(resInst.instituciones || []);
        setAristas(resDag.aristas || []);
      })
      .catch((err) => {
        if (activo) {
          setError(err instanceof Error ? err.message : "Acceso exclusivo para MINISTRO_MASTER.");
        }
      });
    return () => {
      activo = false;
    };
  }, []);

  const handleCrearInstitucion = async (e: React.FormEvent) => {
    e.preventDefault();
    setMensaje(null);
    setError(null);
    try {
      const res = await apiAuthFetch<{ siglas: string; nombre: string }>("/tramites/master/instituciones/", {
        method: "POST",
        body: JSON.stringify({ siglas, nombre, soporta_interoperabilidad: true }),
      });
      setMensaje(`Institución ${res.siglas} (${res.nombre}) registrada en vivo sin despliegue de código.`);
      await cargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error creando institución.");
    }
  };

  const handleCrearAristaDag = async (e: React.FormEvent) => {
    e.preventDefault();
    setMensaje(null);
    setError(null);
    try {
      await apiAuthFetch("/tramites/master/dag/", {
        method: "POST",
        body: JSON.stringify({
          tramite_origen_slug: origenSlug,
          tramite_prerrequisito_slug: preSlug,
          descripcion: "Dependencia configurada por Ministro Master",
        }),
      });
      setMensaje(`Dependencia DAG registrada: ${origenSlug} → ${preSlug}`);
      await cargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ciclo DAG detectado y bloqueado.");
    }
  };

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-6 border-b border-slate-200 pb-5">
        <span className="inline-flex items-center gap-1.5 rounded bg-[#0F294A] px-2.5 py-1 text-[11px] font-semibold text-white">
          <Landmark className="h-3.5 w-3.5" />
          GOBERNANZA SOBERANA · MINISTRO MASTER
        </span>
        <h1 className="mt-2 text-2xl font-bold text-[#0F294A]">
          Consola de Extensibilidad Dinámica y Grafo DAG
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Incorpora nuevos ministerios o entes públicos en vivo y administra dependencias interinstitucionales con protección anti-ciclos DFS 3-colores.
        </p>
      </div>

      {mensaje && (
        <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-emerald-800">
          {mensaje}
        </div>
      )}
      {error && (
        <div className="mb-5 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm font-semibold text-rose-800">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
            <Building2 className="h-5 w-5 text-[#1D4ED8]" />
            Registrar Nueva Institución en Vivo
          </h2>
          <form onSubmit={handleCrearInstitucion} className="mt-4 space-y-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Siglas del Ente</label>
              <input
                type="text"
                value={siglas}
                onChange={(e) => setSiglas(e.target.value.toUpperCase())}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm text-[#0F294A]"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Nombre Oficial</label>
              <input
                type="text"
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-[#0F294A]"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-lg bg-[#0F294A] px-4 py-2 text-xs font-semibold text-white hover:bg-[#163A66]"
            >
              <PlusCircle className="h-4 w-4" />
              Crear Institución en Catálogo
            </button>
          </form>

          <div className="mt-5 border-t border-slate-200 pt-4">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Instituciones Activas ({instituciones.length})
            </h3>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {instituciones.map((inst) => (
                <span
                  key={inst.id}
                  className={`rounded-md border px-2.5 py-1 font-mono text-xs font-semibold ${
                    inst.creado_por_master
                      ? "border-blue-300 bg-blue-50 text-[#1D4ED8]"
                      : "border-slate-200 bg-slate-50 text-[#0F294A]"
                  }`}
                >
                  {inst.siglas}
                </span>
              ))}
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
            <GitBranch className="h-5 w-5 text-[#1D4ED8]" />
            Grafo Acíclico Dirigido (DAG) de Prerrequisitos
          </h2>
          <form onSubmit={handleCrearAristaDag} className="mt-4 space-y-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Slug Trámite Origen</label>
              <input
                type="text"
                value={origenSlug}
                onChange={(e) => setOrigenSlug(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs text-[#0F294A]"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Slug Trámite Prerrequisito</label>
              <input
                type="text"
                value={preSlug}
                onChange={(e) => setPreSlug(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs text-[#0F294A]"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-lg bg-[#1D4ED8] px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              Validar DFS 3-Colores y Agregar Arista
            </button>
          </form>

          <div className="mt-5 space-y-2 border-t border-slate-200 pt-4">
            {aristas.map((ar) => (
              <div key={ar.id} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                <p className="font-mono font-semibold text-[#0F294A]">
                  {ar.tramite_origen__slug} → {ar.tramite_prerrequisito__slug}
                </p>
                {ar.descripcion && <p className="mt-0.5 text-[11px] text-slate-500">{ar.descripcion}</p>}
              </div>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}
