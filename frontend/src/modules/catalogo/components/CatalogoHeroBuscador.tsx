"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, HelpCircle, QrCode, Search, ShieldCheck, X } from "lucide-react";
import type { TramiteResumen } from "../types/catalogo.types";
import { SUGERENCIAS_RAPIDAS, buscarTramitesRankeados } from "../utils/busquedaCatalogo";
import { BuscadorSugerenciasDropdown } from "./BuscadorSugerenciasDropdown";

interface CatalogoHeroBuscadorProps {
  tramites: TramiteResumen[];
  busqueda: string;
  codigoRastreo: string;
  onBusquedaChange: (value: string) => void;
  onCodigoRastreoChange: (value: string) => void;
  onAbrirTramite: (slug: string) => void;
  onRastrearSubmit: (e: React.FormEvent) => void;
}

export function CatalogoHeroBuscador({
  tramites,
  busqueda,
  codigoRastreo,
  onBusquedaChange,
  onCodigoRastreoChange,
  onAbrirTramite,
  onRastrearSubmit,
}: CatalogoHeroBuscadorProps) {
  const [modoHero, setModoHero] = useState<"buscar" | "rastrear">("buscar");
  const [enfocado, setEnfocado] = useState(false);
  const [indiceActivo, setIndiceActivo] = useState(0);
  const [avisoSinResultado, setAvisoSinResultado] = useState(false);

  const resultadosInstantaneos = buscarTramitesRankeados(tramites, busqueda).slice(0, 5);
  const mostrarSugerencias =
    modoHero === "buscar" && enfocado && busqueda.trim().length > 0;

  const handleBuscarSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!busqueda.trim()) return;
    const elegido = resultadosInstantaneos[indiceActivo] || resultadosInstantaneos[0];
    if (elegido) {
      setAvisoSinResultado(false);
      setEnfocado(false);
      onAbrirTramite(elegido.slug);
    } else {
      setAvisoSinResultado(true);
    }
  };

  const handleTeclado = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!mostrarSugerencias || resultadosInstantaneos.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setIndiceActivo((prev) => (prev + 1) % resultadosInstantaneos.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setIndiceActivo((prev) =>
        prev <= 0 ? resultadosInstantaneos.length - 1 : prev - 1
      );
    } else if (e.key === "Escape") {
      setEnfocado(false);
    }
  };

  return (
    <section className="relative isolate overflow-x-clip border-b border-slate-100 bg-white px-4 pb-16 pt-16 text-center sm:px-6 sm:pb-24 sm:pt-24">
      <div
        aria-hidden="true"
        className="focus-blue-aura animate-ambient-glow pointer-events-none absolute left-1/2 top-[52%] -z-10 h-[360px] w-[min(92vw,760px)] rounded-full sm:h-[420px]"
      />

      <div className="animate-fade-up mx-auto max-w-2xl">
        <p className="inline-flex items-center gap-2 rounded-full border border-slate-200/80 bg-white/90 px-3.5 py-1 text-[11px] font-semibold tracking-wide text-slate-500 backdrop-blur-xs">
          <span className="h-1.5 w-1.5 rounded-full bg-[#2563EB]" aria-hidden="true" />
          SAIME · SAREN · SENIAT
        </p>

        <h1 className="mt-5 text-3xl font-bold tracking-tight text-[#0F294A] sm:text-5xl sm:leading-[1.1]">
          {modoHero === "buscar" ? (
            <>
              Haz tu trámite{" "}
              <span className="text-[#2563EB]">sin vueltas</span>
            </>
          ) : (
            "Sigue tu trámite en segundos"
          )}
        </h1>

        <p className="mx-auto mt-3.5 max-w-lg text-sm leading-relaxed text-slate-500 sm:text-base">
          {modoHero === "buscar"
            ? "Cuéntanos qué trámite necesitas y te mostraremos los recaudos exactos. Súbelos aquí, sigue cada revisión y sabrás cuándo está todo listo para retirar."
            : "Escribe tu código de expediente o entra a tu panel para ver cómo va tu solicitud."}
        </p>
      </div>

      <div
        className="animate-fade-up relative mx-auto mt-8 max-w-2xl"
        style={{ animationDelay: "70ms" }}
      >
        {modoHero === "buscar" ? (
          <div className="relative">
            <form
              onSubmit={handleBuscarSubmit}
              className="focus-pill group flex items-center rounded-full px-3 py-2 sm:px-4 sm:py-2.5"
            >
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
                enterKeyHint="go"
                autoComplete="off"
                value={busqueda}
                onFocus={() => setEnfocado(true)}
                onBlur={() => setTimeout(() => setEnfocado(false), 160)}
                onKeyDown={handleTeclado}
                onChange={(e) => {
                  onBusquedaChange(e.target.value);
                  setIndiceActivo(0);
                  setAvisoSinResultado(false);
                }}
                placeholder="¿Qué trámite necesitas hoy? Ej. renovar cédula, pasaporte, RIF..."
                className="min-w-0 flex-1 bg-transparent px-3 py-2 text-base text-[#0F294A] placeholder:text-slate-400 focus:outline-none sm:px-3.5 sm:py-2.5"
              />
              {busqueda && (
                <button
                  type="button"
                  onClick={() => {
                    onBusquedaChange("");
                    setAvisoSinResultado(false);
                  }}
                  aria-label="Limpiar búsqueda"
                  className="mr-1 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-slate-400 transition hover:bg-slate-100 hover:text-[#0F294A]"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
              <button
                type="submit"
                aria-label="Ir al trámite"
                className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#2563EB] text-white shadow-[0_4px_14px_rgba(37,99,235,0.3)] transition hover:bg-blue-700"
              >
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            {mostrarSugerencias && (
              <BuscadorSugerenciasDropdown
                busqueda={busqueda}
                resultados={resultadosInstantaneos}
                indiceActivo={indiceActivo}
                onIndiceChange={setIndiceActivo}
                onSeleccionar={onAbrirTramite}
              />
            )}

            {avisoSinResultado && !mostrarSugerencias && (
              <p className="mt-2 text-xs font-medium text-rose-600">
                No encontramos un trámite exacto para «{busqueda}». Elige uno de los accesos rápidos o explora el catálogo abajo.
              </p>
            )}
          </div>
        ) : (
          <form
            onSubmit={onRastrearSubmit}
            className="focus-pill group flex items-center rounded-full px-3 py-2 sm:px-4 sm:py-2.5"
          >
            <QrCode
              aria-hidden="true"
              className="ml-2 h-5 w-5 shrink-0 text-slate-400 transition-colors duration-200 group-focus-within:text-[#2563EB]"
            />
            <label htmlFor="codigo-expediente-rastreo" className="sr-only">
              Código de expediente para rastrear
            </label>
            <input
              id="codigo-expediente-rastreo"
              type="text"
              autoFocus
              autoCapitalize="characters"
              autoCorrect="off"
              enterKeyHint="search"
              value={codigoRastreo}
              onChange={(e) => onCodigoRastreoChange(e.target.value)}
              placeholder="Ej. EXP-2026-SAIME-A1B2"
              className="min-w-0 flex-1 bg-transparent px-3 py-2 font-mono text-base text-[#0F294A] placeholder:font-sans placeholder:text-slate-400 focus:outline-none sm:px-3.5 sm:py-2.5 sm:text-[15px]"
            />
            <button
              type="submit"
              className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.3)] transition hover:bg-blue-700 sm:px-4"
            >
              {codigoRastreo.trim() ? "Rastrear" : "Ver mi panel"}
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </form>
        )}

        <div
          role="tablist"
          aria-label="Modo de inicio"
          className="mt-5 inline-flex items-center gap-1 rounded-full bg-white/75 p-1 ring-1 ring-slate-200/70 backdrop-blur-xs"
        >
          <button
            type="button"
            role="tab"
            aria-selected={modoHero === "buscar"}
            onClick={() => setModoHero("buscar")}
            className={`rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              modoHero === "buscar"
                ? "bg-white text-[#0F294A] shadow-xs ring-1 ring-slate-200/80"
                : "text-slate-500 hover:text-[#0F294A]"
            }`}
          >
            Buscar trámite
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={modoHero === "rastrear"}
            onClick={() => setModoHero("rastrear")}
            className={`rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              modoHero === "rastrear"
                ? "bg-white text-[#0F294A] shadow-xs ring-1 ring-slate-200/80"
                : "text-slate-500 hover:text-[#0F294A]"
            }`}
          >
            Ver mi trámite
          </button>
        </div>

        {modoHero === "buscar" ? (
          <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
            {SUGERENCIAS_RAPIDAS.map((item) => (
              <button
                key={item.slug}
                type="button"
                onClick={() => onAbrirTramite(item.slug)}
                className="rounded-full border border-slate-200/80 bg-white/85 px-3.5 py-1.5 text-xs font-medium text-slate-600 backdrop-blur-xs transition hover:border-[#2563EB]/40 hover:text-[#2563EB]"
              >
                {item.etiqueta}
              </button>
            ))}
          </div>
        ) : (
          <p className="mt-5 text-xs text-slate-500">
            Si no tienes tu código a la mano, deja el campo vacío y pulsa{" "}
            <span className="font-semibold text-[#0F294A]">Ver mi panel</span> para entrar a tu cuenta.
          </p>
        )}
      </div>

      <div className="mx-auto mt-10 flex max-w-xl flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs font-medium text-slate-400">
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck className="h-3.5 w-3.5 text-[#2563EB]" aria-hidden="true" />
          Código único para cada documento
        </span>
        <Link
          href="/como-funciona"
          className="inline-flex items-center gap-1.5 font-semibold text-[#2563EB] hover:underline"
        >
          <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
          ¿Cómo funciona paso a paso?
        </Link>
      </div>
    </section>
  );
}
