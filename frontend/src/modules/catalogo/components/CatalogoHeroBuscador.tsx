"use client";

import Link from "next/link";
import { FolderKanban, HelpCircle, Search, ShieldCheck } from "lucide-react";
import { SUGERENCIAS_RAPIDAS } from "../utils/busquedaCatalogo";
import { RastreadorExpedienteBar } from "./RastreadorExpedienteBar";

interface CatalogoHeroBuscadorProps {
  busqueda: string;
  codigoRastreo: string;
  onBusquedaChange: (value: string) => void;
  onCodigoRastreoChange: (value: string) => void;
  onRastrearSubmit: (e: React.FormEvent) => void;
}

export function CatalogoHeroBuscador({
  busqueda,
  codigoRastreo,
  onBusquedaChange,
  onCodigoRastreoChange,
  onRastrearSubmit,
}: CatalogoHeroBuscadorProps) {
  return (
    <section className="relative overflow-hidden border-b border-slate-200/70 bg-gradient-to-b from-white via-[#F8FAFC] to-[#F8FAFC] px-4 pb-12 pt-14 text-center sm:px-6 sm:pt-20">
      <div className="animate-fade-up mx-auto max-w-3xl">
        <p className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1 text-xs font-semibold text-[#0F294A] shadow-2xs">
          <span className="h-2 w-2 rounded-full bg-[#2563EB]" aria-hidden="true" />
          SAIME · SAREN · SENIAT en un solo portal
        </p>

        <h1 className="mx-auto mt-5 max-w-2xl text-4xl font-bold tracking-tight text-[#0F294A] sm:text-5xl sm:leading-[1.1]">
          Resuelve tu trámite público{" "}
          <span className="text-[#2563EB]">sin filas ni dudas</span>
        </h1>

        <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
          Descubre tus requisitos exactos, carga tus documentos de forma segura y sigue cada revisión hasta retirar tu trámite.
        </p>
      </div>

      <div
        className="animate-fade-up relative mx-auto mt-9 max-w-3xl"
        style={{ animationDelay: "80ms" }}
      >
        <div
          aria-hidden="true"
          className="animate-ambient-glow pointer-events-none absolute left-1/2 top-1/2 -z-10 h-36 w-[92%] rounded-full bg-gradient-to-r from-blue-400/20 via-sky-300/25 to-indigo-400/20 blur-2xl"
        />

        <div className="group relative rounded-2xl border border-slate-300/90 bg-white px-3 py-2 shadow-xl shadow-slate-200/60 transition-all duration-300 focus-within:-translate-y-0.5 focus-within:border-[#2563EB] focus-within:ring-4 focus-within:ring-blue-500/15 sm:px-4 sm:py-2.5">
          <div className="flex items-center">
            <Search
              aria-hidden="true"
              className="ml-2 h-5 w-5 shrink-0 text-slate-400 transition-colors duration-200 group-focus-within:text-[#2563EB]"
            />
            <label htmlFor="buscador-tramites" className="sr-only">
              Buscar trámite o institución pública
            </label>
            <input
              id="buscador-tramites"
              type="text"
              value={busqueda}
              onChange={(e) => onBusquedaChange(e.target.value)}
              placeholder="¿Qué necesitas hoy? Ej. «Renovar cédula», «RIF» o «Título SAREN»"
              className="w-full bg-transparent px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none sm:text-lg"
            />
            {busqueda && (
              <button
                type="button"
                onClick={() => onBusquedaChange("")}
                className="mr-1 rounded-xl px-3 py-1.5 text-xs font-semibold text-slate-500 transition hover:bg-slate-100 hover:text-[#0F294A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
              >
                Limpiar
              </button>
            )}
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          <span className="text-xs font-medium text-slate-400">Frecuentes:</span>
          {SUGERENCIAS_RAPIDAS.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => onBusquedaChange(item)}
              className="rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-600 transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:bg-blue-50/70 hover:text-[#0F294A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      <RastreadorExpedienteBar
        codigoRastreo={codigoRastreo}
        onCodigoChange={onCodigoRastreoChange}
        onSubmit={onRastrearSubmit}
      />

      <div className="mx-auto mt-7 flex max-w-3xl flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />
          Se crea un código único para cada documento
        </span>
        <span className="inline-flex items-center gap-1.5">
          <FolderKanban className="h-4 w-4 text-[#2563EB]" aria-hidden="true" />
          Atención directa por ente competente
        </span>
        <Link
          href="/como-funciona"
          className="inline-flex items-center gap-1.5 font-semibold text-[#2563EB] hover:underline"
        >
          <HelpCircle className="h-4 w-4" aria-hidden="true" />
          ¿Cómo funciona paso a paso?
        </Link>
      </div>
    </section>
  );
}
