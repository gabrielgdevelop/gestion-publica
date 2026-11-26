"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Search, ArrowRight, Building2, Home, Clock } from "lucide-react";
import { SESION_EVENTO, obtenerUsuarioGuardado } from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import type { CategoriaTramite, TramiteResumen } from "../types/catalogo.types";

const CATEGORIAS: ("Todas" | CategoriaTramite)[] = [
  "Todas",
  "Identidad",
  "Tributario",
  "Inmobiliario",
  "Registros",
  "Vivienda",
  "Salud",
];

const SUGERENCIAS_RAPIDAS = [
  "Renovar cédula",
  "Compra-Venta Inmueble",
  "Cédula Catastral",
  "Actualizar RIF",
  "SAIME",
  "REG_INMOB",
];

interface CatalogoViewProps {
  tramitesIniciales: TramiteResumen[];
}

export function CatalogoView({ tramitesIniciales }: CatalogoViewProps) {
  const [busqueda, setBusqueda] = useState("");
  const [categoriaActiva, setCategoriaActiva] = useState<"Todas" | CategoriaTramite>("Todas");

  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);
  const [busquedaPendiente, setBusquedaPendiente] = useState("");

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioGuardado());
    sincronizar();
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => window.removeEventListener(SESION_EVENTO, sincronizar);
  }, []);

  const handleIntentarBuscar = (valor: string) => {
    if (!usuario && valor.trim().length > 0) {
      setBusquedaPendiente(valor);
      setMostrarAuth(true);
      return;
    }
    setBusqueda(valor);
  };

  const tramitesFiltrados = tramitesIniciales.filter((t) => {
    const q = busqueda.trim().toLowerCase();
    const coincideTexto =
      !q ||
      t.titulo.toLowerCase().includes(q) ||
      t.descripcionCorta.toLowerCase().includes(q) ||
      t.institucion.siglas.toLowerCase().includes(q) ||
      t.institucion.nombre.toLowerCase().includes(q) ||
      t.categoria.toLowerCase().includes(q);
    const coincideCat = categoriaActiva === "Todas" || t.categoria === categoriaActiva;
    return coincideTexto && coincideCat;
  });

  return (
    <div className="pb-20">
      {/* Hero estilo Claude */}
      <section className="relative mx-auto max-w-4xl overflow-hidden px-4 pb-12 pt-16 text-center sm:px-6 sm:pt-24">
        <div className="animate-fade-up">
          <h1 className="mx-auto max-w-2xl text-4xl font-bold tracking-tight text-[#0F294A] sm:text-5xl sm:leading-[1.12]">
            ¿Qué trámite necesitas resolver hoy?
          </h1>

          <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
            Desde renovar tu cédula hasta protocolizar un inmueble. Identificamos tu caso exacto y validamos con el Estado qué recaudos ya no tienes que llevar en físico.
          </p>
        </div>

        {/* Barra de búsqueda amplia con aura animada */}
        <div className="animate-fade-up relative mx-auto mt-10 max-w-3xl" style={{ animationDelay: "90ms" }}>
          <div
            aria-hidden="true"
            className="animate-ambient-glow pointer-events-none absolute left-1/2 top-1/2 -z-10 h-40 w-[94%] rounded-full bg-gradient-to-r from-blue-400/25 via-sky-300/30 to-indigo-400/25 blur-2xl"
          />

          <div className="group relative rounded-2xl border border-slate-300/90 bg-white/95 px-3 py-2.5 shadow-xl shadow-slate-200/70 backdrop-blur-xs transition-all duration-300 focus-within:-translate-y-0.5 focus-within:border-[#2563EB] focus-within:ring-4 focus-within:ring-blue-500/15 sm:px-4 sm:py-3">
            <div className="flex items-center">
              <Search className="ml-2 h-6 w-6 shrink-0 text-slate-400 transition-colors duration-200 group-focus-within:text-[#2563EB]" />
              <input
                type="text"
                value={busqueda}
                onChange={(e) => handleIntentarBuscar(e.target.value)}
                placeholder="Escribe el trámite o ente... ej. «Compra-Venta Inmueble», «Catastro» o «RIF»"
                className="w-full bg-transparent px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none sm:py-3.5 sm:text-lg"
              />
              {busqueda && (
                <button
                  type="button"
                  onClick={() => setBusqueda("")}
                  className="mr-1 rounded-xl px-3 py-1.5 text-xs font-medium text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
                >
                  Limpiar
                </button>
              )}
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs text-slate-400">Frecuentes:</span>
            {SUGERENCIAS_RAPIDAS.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => handleIntentarBuscar(item)}
                className="rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-600 transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:bg-blue-50/70 hover:text-[#0F294A] active:translate-y-0"
              >
                {item}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Catálogo Unificado */}
      <main className="animate-fade-up mx-auto max-w-6xl px-4 pt-4 sm:px-6 lg:px-8" style={{ animationDelay: "160ms" }}>
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
          <div className="flex flex-wrap items-center gap-1.5">
            {CATEGORIAS.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategoriaActiva(cat)}
                className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition-all duration-200 ${
                  categoriaActiva === cat
                    ? "bg-[#0F294A] text-white shadow-xs"
                    : "text-slate-600 hover:bg-slate-100 hover:text-[#0F294A]"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <span className="text-xs font-medium text-slate-400">
            {tramitesFiltrados.length}{" "}
            {tramitesFiltrados.length === 1 ? "trámite disponible" : "trámites disponibles"}
          </span>
        </div>

        {tramitesFiltrados.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white py-14 text-center">
            <p className="text-sm font-medium text-slate-700">
              No encontramos trámites para «{busqueda}»
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Prueba buscando por institución (SAIME, SENIAT, REG_INMOB, CATASTRO_CARONI) o selecciona «Todas».
            </p>
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {tramitesFiltrados.map((tramite) => (
              <Link
                key={tramite.id}
                href={`/tramites/${tramite.slug}`}
                className="group flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-6 transition-all duration-300 hover:-translate-y-1 hover:border-blue-300 hover:shadow-lg hover:shadow-slate-200/70"
              >
                <div>
                  <div className="mb-4 flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-md bg-slate-100 px-2.5 py-1 text-xs font-semibold text-[#0F294A] transition-colors group-hover:bg-blue-50">
                      <Building2 className="h-3.5 w-3.5 text-slate-500 group-hover:text-[#2563EB]" />
                      {tramite.institucion.siglas}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {tramite.requiere_inmueble && (
                        <span className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700">
                          <Home className="h-3 w-3" />
                          Inmueble
                        </span>
                      )}
                      <span className="text-xs font-medium text-slate-400">
                        {tramite.categoria}
                      </span>
                    </div>
                  </div>

                  <h2 className="text-lg font-bold tracking-tight text-[#0F294A] transition-colors group-hover:text-[#2563EB]">
                    {tramite.titulo}
                  </h2>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {tramite.descripcionCorta}
                  </p>

                  {tramite.tiempo_estimado && (
                    <div className="mt-4 flex items-center gap-3 text-xs text-slate-500">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5 text-slate-400" />
                        {tramite.tiempo_estimado}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        {tramite.version}
                      </span>
                    </div>
                  )}
                </div>

                <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4 text-sm font-semibold text-[#2563EB]">
                  <span>Consultar mi caso</span>
                  <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1.5" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>

      <AuthGateModal
        abierto={mostrarAuth}
        onCerrar={() => setMostrarAuth(false)}
        onAutenticado={(u) => {
          setUsuario(u);
          setMostrarAuth(false);
          if (busquedaPendiente) setBusqueda(busquedaPendiente);
        }}
      />
    </div>
  );
}
