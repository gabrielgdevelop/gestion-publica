"use client";

import { useState } from "react";
import Link from "next/link";
import { Search, ArrowRight, Building2, Sparkles } from "lucide-react";
import type { CategoriaTramite, TramiteResumen } from "../types/catalogo.types";

const CATEGORIAS: ("Todas" | CategoriaTramite)[] = [
  "Todas",
  "Identidad",
  "Tributario",
  "Registros",
  "Salud",
  "Vivienda",
];

const SUGERENCIAS_RAPIDAS = [
  "Renovar cédula",
  "Actualizar RIF",
  "Registrar título",
  "SAIME",
  "SAREN",
];

interface CatalogoViewProps {
  tramitesIniciales: TramiteResumen[];
}

export function CatalogoView({ tramitesIniciales }: CatalogoViewProps) {
  const [busqueda, setBusqueda] = useState("");
  const [categoriaActiva, setCategoriaActiva] = useState<"Todas" | CategoriaTramite>("Todas");

  const tramitesFiltrados = tramitesIniciales.filter((t) => {
    const q = busqueda.trim().toLowerCase();
    const coincideTexto =
      !q ||
      t.titulo.toLowerCase().includes(q) ||
      t.descripcionCorta.toLowerCase().includes(q) ||
      t.institucion.siglas.toLowerCase().includes(q) ||
      t.institucion.nombre.toLowerCase().includes(q);
    const coincideCat = categoriaActiva === "Todas" || t.categoria === categoriaActiva;
    return coincideTexto && coincideCat;
  });

  return (
    <div className="pb-20">
      {/* Hero estilo Claude: protagonismo absoluto en el centro */}
      <section className="mx-auto max-w-4xl px-4 pb-12 pt-16 text-center sm:px-6 sm:pt-24">

        <h1 className="mx-auto max-w-2xl text-4xl font-bold tracking-tight text-[#0F294A] sm:text-5xl sm:leading-[1.12]">
          ¿Qué trámite necesitas resolver hoy?
        </h1>

        <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
          Cuéntanos qué buscas. Identificamos tu caso exacto y validamos con el Estado qué documentos ya no tienes que llevar en físico.
        </p>

        {/* Caja de búsqueda protagonista */}
        <div className="mx-auto mt-9 max-w-2xl">
          <div className="group relative rounded-2xl border border-slate-300/90 bg-white p-2 shadow-lg shadow-slate-200/60 transition-all focus-within:border-[#2563EB] focus-within:ring-4 focus-within:ring-blue-500/10">
            <div className="flex items-center">
              <Search className="ml-3.5 h-5 w-5 shrink-0 text-slate-400 transition group-focus-within:text-[#2563EB]" />
              <input
                type="text"
                value={busqueda}
                onChange={(e) => setBusqueda(e.target.value)}
                placeholder="Escribe el trámite o ente... ej. «Renovar mi cédula» o «RIF»"
                className="w-full bg-transparent px-3.5 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none"
              />
              {busqueda && (
                <button
                  type="button"
                  onClick={() => setBusqueda("")}
                  className="mr-2 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                >
                  Limpiar
                </button>
              )}
            </div>
          </div>

          {/* Sugerencias rápidas clicables */}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs text-slate-400">Frecuentes:</span>
            {SUGERENCIAS_RAPIDAS.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setBusqueda(item)}
                className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-600 transition hover:border-blue-300 hover:bg-blue-50/50 hover:text-[#0F294A]"
              >
                {item}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Catálogo Unificado minimalista */}
      <main className="mx-auto max-w-6xl px-4 pt-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
          <div className="flex flex-wrap items-center gap-1.5">
            {CATEGORIAS.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategoriaActiva(cat)}
                className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition ${
                  categoriaActiva === cat
                    ? "bg-[#0F294A] text-white"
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
              Prueba buscando por institución (SAIME, SENIAT, SAREN) o selecciona «Todas».
            </p>
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {tramitesFiltrados.map((tramite) => (
              <Link
                key={tramite.id}
                href={`/tramites/${tramite.slug}`}
                className="group flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-6 transition-all hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md hover:shadow-slate-200/60"
              >
                <div>
                  <div className="mb-4 flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 rounded-md bg-slate-100 px-2.5 py-1 text-xs font-semibold text-[#0F294A]">
                      <Building2 className="h-3.5 w-3.5 text-slate-500" />
                      {tramite.institucion.siglas}
                    </span>
                    <span className="text-xs font-medium text-slate-400">
                      {tramite.categoria}
                    </span>
                  </div>

                  <h2 className="text-lg font-bold tracking-tight text-[#0F294A] transition group-hover:text-[#2563EB]">
                    {tramite.titulo}
                  </h2>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {tramite.descripcionCorta}
                  </p>
                </div>

                <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4 text-sm font-semibold text-[#2563EB]">
                  <span>Consultar mi caso</span>
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}