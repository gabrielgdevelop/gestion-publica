"use client";

import { useEffect, useState } from "react";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  FilePlus2,
  Landmark,
  Link2,
  PlusCircle,
  ShieldAlert,
} from "lucide-react";
import { apiAuthFetch } from "@/core/api/apiClient";
import { obtenerTramites } from "@/modules/catalogo/services/catalogo.service";
import type { TramiteResumen } from "@/modules/catalogo/types/catalogo.types";

interface InstItem {
  id: number;
  siglas: string;
  nombre: string;
  creado_por_master: boolean;
}

interface DependenciaItem {
  id: number;
  tramite_origen__slug: string;
  tramite_origen__titulo: string;
  tramite_prerrequisito__slug: string;
  tramite_prerrequisito__titulo: string;
  descripcion: string;
}

export function MasterPanel() {
  const [instituciones, setInstituciones] = useState<InstItem[]>([]);
  const [dependencias, setDependencias] = useState<DependenciaItem[]>([]);
  const [tramites, setTramites] = useState<TramiteResumen[]>([]);

  const [siglas, setSiglas] = useState("");
  const [nombre, setNombre] = useState("");
  const [nuevoTrInst, setNuevoTrInst] = useState("");
  const [nuevoTrTitulo, setNuevoTrTitulo] = useState("");
  const [nuevoTrSlug, setNuevoTrSlug] = useState("");
  const [nuevoTrDesc, setNuevoTrDesc] = useState("");
  const [nuevoTrMonto, setNuevoTrMonto] = useState("0");
  const [nuevoTrCanal, setNuevoTrCanal] = useState("MIXTO_TAQUILLA");
  const [origenSlug, setOrigenSlug] = useState("");
  const [preSlug, setPreSlug] = useState("");
  const [descripcionRegla, setDescripcionRegla] = useState("");

  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cargar = async () => {
    setError(null);
    try {
      const [resInst, resDag, listaTramites] = await Promise.all([
        apiAuthFetch<{ instituciones: InstItem[] }>("/tramites/master/instituciones/"),
        apiAuthFetch<{ aristas: DependenciaItem[] }>("/tramites/master/dag/"),
        obtenerTramites().catch(() => []),
      ]);
      setInstituciones(resInst.instituciones || []);
      setDependencias(resDag.aristas || []);
      setTramites(listaTramites);
      if ((resInst.instituciones || []).length > 0) {
        setNuevoTrInst((prev) => prev || resInst.instituciones[0].siglas);
      }
      if (listaTramites.length >= 2) {
        setOrigenSlug((prev) => prev || listaTramites[0].slug);
        setPreSlug((prev) => prev || listaTramites[1].slug);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Esta sección es exclusiva para el rol de Administración Master."
      );
    }
  };

  useEffect(() => {
    void cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCrearInstitucion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!siglas.trim() || !nombre.trim()) return;
    setMensaje(null);
    setError(null);
    try {
      const res = await apiAuthFetch<{ siglas: string; nombre: string }>(
        "/tramites/master/instituciones/",
        {
          method: "POST",
          body: JSON.stringify({
            siglas: siglas.trim().toUpperCase(),
            nombre: nombre.trim(),
            soporta_interoperabilidad: true,
          }),
        }
      );
      setMensaje(`Institución ${res.siglas} (${res.nombre}) incorporada al catálogo nacional.`);
      setSiglas("");
      setNombre("");
      await cargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo registrar la institución.");
    }
  };

  const handleCrearTramite = async (e: React.FormEvent) => {
    e.preventDefault();
    const slugLimpio = (nuevoTrSlug || nuevoTrTitulo)
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
    if (!nuevoTrInst || !nuevoTrTitulo.trim() || !slugLimpio) return;
    setMensaje(null);
    setError(null);
    try {
      const res = await apiAuthFetch<{ slug: string; titulo: string }>(
        "/tramites/master/tramites/",
        {
          method: "POST",
          body: JSON.stringify({
            institucion_siglas: nuevoTrInst,
            slug: slugLimpio,
            titulo: nuevoTrTitulo.trim(),
            descripcion_corta: nuevoTrDesc.trim() || nuevoTrTitulo.trim(),
            monto_base_usd: nuevoTrMonto || "0",
            canal: nuevoTrCanal,
          }),
        }
      );
      setMensaje(`Trámite «${res.titulo}» (${res.slug}) publicado en el catálogo nacional.`);
      setNuevoTrTitulo("");
      setNuevoTrSlug("");
      setNuevoTrDesc("");
      setNuevoTrMonto("0");
      await cargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear el trámite.");
    }
  };

  const handleCrearDependencia = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!origenSlug || !preSlug) return;
    setMensaje(null);
    setError(null);
    try {
      await apiAuthFetch("/tramites/master/dag/", {
        method: "POST",
        body: JSON.stringify({
          tramite_origen_slug: origenSlug,
          tramite_prerrequisito_slug: preSlug,
          descripcion:
            descripcionRegla.trim() || "Requisito previo configurado por administración.",
        }),
      });
      setMensaje("Regla de prerrequisito guardada correctamente.");
      setDescripcionRegla("");
      await cargar();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se puede guardar esta regla porque crearía una dependencia circular imposible entre trámites."
      );
    }
  };

  return (
    <div className="space-y-6">
      <div className="border-b border-slate-200 pb-4">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#0F294A] px-3 py-1 text-[11px] font-semibold text-white">
          <Landmark className="h-3.5 w-3.5" />
          Administración Nacional
        </span>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#0F294A]">
          Instituciones y Requisitos entre Trámites
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Incorpora nuevos entes públicos al portal y define qué trámite debe estar aprobado antes de
          poder solicitar otro (el sistema bloquea automáticamente reglas circulares imposibles).
        </p>
      </div>

      {mensaje && (
        <div className="flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {mensaje}
        </div>
      )}
      {error && (
        <div className="flex items-start gap-2 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-800">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Tarjeta 1: Nuevas Instituciones */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
            <Building2 className="h-5 w-5 text-[#1D4ED8]" />
            Registrar Nueva Institución
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Agrega un nuevo ministerio, servicio autónomo o ente público para que aparezca de
            inmediato en el catálogo ciudadano.
          </p>

          <form onSubmit={handleCrearInstitucion} className="mt-4 space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Siglas de la institución
              </label>
              <input
                type="text"
                required
                value={siglas}
                onChange={(e) => setSiglas(e.target.value.toUpperCase())}
                placeholder="Ej. MPPCT, CONATEL, IVSS..."
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 font-mono text-sm text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Nombre oficial completo
              </label>
              <input
                type="text"
                required
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                placeholder="Ej. Instituto Venezolano de los Seguros Sociales"
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#163A66]"
            >
              <PlusCircle className="h-4 w-4" />
              Agregar institución al catálogo
            </button>
          </form>

          <div className="mt-5 border-t border-slate-100 pt-4">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Instituciones registradas ({instituciones.length})
            </h3>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {instituciones.map((inst) => (
                <span
                  key={inst.id}
                  title={inst.nombre}
                  className={`rounded-lg border px-2.5 py-1 text-xs font-semibold ${
                    inst.creado_por_master
                      ? "border-blue-200 bg-blue-50 text-[#1D4ED8]"
                      : "border-slate-200 bg-slate-50 text-[#0F294A]"
                  }`}
                >
                  {inst.siglas}
                </span>
              ))}
            </div>
          </div>
        </section>

        {/* Tarjeta 2: Prerrequisitos entre Trámites */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
            <Link2 className="h-5 w-5 text-[#1D4ED8]" />
            Prerrequisitos entre Trámites
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-slate-500">
            Establece el orden lógico entre trámites (por ejemplo: para solicitar{" "}
            <strong>Pasaporte</strong> se requiere tener <strong>Cédula vigente</strong>). Si
            intentas crear un bucle imposible (A requiere B y B requiere A), el sistema lo impide.
          </p>

          <form onSubmit={handleCrearDependencia} className="mt-4 space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Cuando el ciudadano solicita el trámite:
              </label>
              <select
                value={origenSlug}
                onChange={(e) => setOrigenSlug(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs font-medium text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              >
                {tramites.map((t) => (
                  <option key={t.slug} value={t.slug}>
                    {t.institucion.siglas} · {t.titulo}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Debe tener previamente aprobado:
              </label>
              <select
                value={preSlug}
                onChange={(e) => setPreSlug(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs font-medium text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              >
                {tramites.map((t) => (
                  <option key={t.slug} value={t.slug}>
                    {t.institucion.siglas} · {t.titulo}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Motivo normativo (opcional)
              </label>
              <input
                type="text"
                value={descripcionRegla}
                onChange={(e) => setDescripcionRegla(e.target.value)}
                placeholder="Ej. Identidad civil obligatoria para emitir este documento"
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
            </div>

            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700"
            >
              <Link2 className="h-4 w-4" />
              Guardar regla de prerrequisito
            </button>
          </form>

          <div className="mt-5 space-y-2 border-t border-slate-100 pt-4">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Reglas activas ({dependencias.length})
            </h3>
            {dependencias.map((dep) => (
              <div
                key={dep.id}
                className="rounded-xl border border-slate-200 bg-slate-50/80 p-3 text-xs"
              >
                <div className="flex flex-wrap items-center gap-1.5 font-semibold text-[#0F294A]">
                  <span>{dep.tramite_origen__titulo}</span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-bold text-[#1D4ED8]">
                    requiere
                    <ArrowRight className="h-2.5 w-2.5" />
                  </span>
                  <span>{dep.tramite_prerrequisito__titulo}</span>
                </div>
                {dep.descripcion && (
                  <p className="mt-1 text-[11px] text-slate-500">{dep.descripcion}</p>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Tarjeta 3: Crear Nuevo Trámite en el Catálogo Nacional */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
          <FilePlus2 className="h-5 w-5 text-[#1D4ED8]" />
          Crear Nuevo Trámite en el Catálogo Nacional
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Publica nuevos trámites directamente bajo cualquier institución registrada (ej. SAREN, SAIME, MPPE) y luego vincula sus prerrequisitos en la tarjeta superior.
        </p>

        <form onSubmit={handleCrearTramite} className="mt-4 grid gap-3.5 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Institución</label>
            <select
              value={nuevoTrInst}
              onChange={(e) => setNuevoTrInst(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs font-medium text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
            >
              {instituciones.map((inst) => (
                <option key={inst.id} value={inst.siglas}>
                  {inst.siglas} · {inst.nombre}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">Título del trámite</label>
            <input
              type="text"
              required
              value={nuevoTrTitulo}
              onChange={(e) => setNuevoTrTitulo(e.target.value)}
              placeholder="Ej. Registro de Partida de Nacimiento Certificada"
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Identificador URL / Slug (opcional, se genera automático)
            </label>
            <input
              type="text"
              value={nuevoTrSlug}
              onChange={(e) => setNuevoTrSlug(e.target.value)}
              placeholder="partida-nacimiento-certificada-saren"
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 font-mono text-xs text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Arancel (USD)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={nuevoTrMonto}
                onChange={(e) => setNuevoTrMonto(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Canal</label>
              <select
                value={nuevoTrCanal}
                onChange={(e) => setNuevoTrCanal(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              >
                <option value="DIGITAL">100% Digital</option>
                <option value="MIXTO_TAQUILLA">Pre-validación + Taquilla</option>
              </select>
            </div>
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700">Descripción breve</label>
            <input
              type="text"
              value={nuevoTrDesc}
              onChange={(e) => setNuevoTrDesc(e.target.value)}
              placeholder="Explica al ciudadano qué obtiene y cuándo debe solicitarlo..."
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-[#0F294A] focus:border-[#2563EB] focus:bg-white focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-[#163A66]"
            >
              <FilePlus2 className="h-4 w-4" />
              Publicar trámite en el catálogo
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
