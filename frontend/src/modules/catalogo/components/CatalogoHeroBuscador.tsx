"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, LifeBuoy, QrCode, Search, X } from "lucide-react";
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
    <section className="border-b border-slate-200 bg-gradient-to-b from-[#0F294A] to-[#13335C] px-4 py-16 text-white sm:px-6 sm:py-24 lg:py-28">
      <div className="mx-auto max-w-5xl">
        <h1 className="max-w-3xl text-3xl font-bold tracking-tight text-white sm:text-5xl sm:leading-[1.12]">
          {modoHero === "buscar"
            ? "Gestión Digital de Trámites Públicos"
            : "Seguimiento y Verificación de Expedientes"}
        </h1>

        <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-200/90 sm:text-lg">
          {modoHero === "buscar"
            ? "Consulta tus requisitos exactos por perfil legal, reutiliza documentos validados de tu Bóveda y verifica tu comprobante oficial en línea."
            : "Ingresa tu código de expediente TVE-2026-... o tu token QR para consultar el estado en tiempo real."}
        </p>

        {/* Selector de modo sobrio */}
        <div
          role="tablist"
          aria-label="Modo de consulta"
          className="mt-8 inline-flex items-center gap-1 rounded-xl bg-white/10 p-1.5"
        >
          <button
            type="button"
            role="tab"
            aria-selected={modoHero === "buscar"}
            onClick={() => setModoHero("buscar")}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition sm:text-sm ${
              modoHero === "buscar"
                ? "bg-white text-[#0F294A] shadow-xs"
                : "text-slate-200 hover:text-white"
            }`}
          >
            Buscar trámite
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={modoHero === "rastrear"}
            onClick={() => setModoHero("rastrear")}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition sm:text-sm ${
              modoHero === "rastrear"
                ? "bg-white text-[#0F294A] shadow-xs"
                : "text-slate-200 hover:text-white"
            }`}
          >
            Rastrear expediente (TVE)
          </button>
        </div>

        {/* Buscador estructurado institucional */}
        <div className="relative mt-5">
          {modoHero === "buscar" ? (
            <div className="relative">
              <form
                onSubmit={handleBuscarSubmit}
                className="flex items-center rounded-2xl border border-slate-200 bg-white p-2 shadow-lg focus-within:ring-2 focus-within:ring-blue-400"
              >
                <Search
                  aria-hidden="true"
                  className="ml-3 h-5 w-5 shrink-0 text-slate-400"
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
                  placeholder="Ej. renovar cédula, pasaporte, inscripción RIF, licencia juvenil, título bachiller..."
                  className="min-w-0 flex-1 bg-transparent px-3 py-3 text-sm text-[#0F294A] placeholder:text-slate-400 focus:outline-none sm:text-base"
                />
                {busqueda && (
                  <button
                    type="button"
                    onClick={() => {
                      onBusquedaChange("");
                      setAvisoSinResultado(false);
                    }}
                    aria-label="Limpiar búsqueda"
                    className="mr-1 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-[#0F294A]"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
                <button
                  type="submit"
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#1D4ED8] px-5 py-3 text-xs font-semibold text-white transition hover:bg-blue-700 sm:text-sm"
                >
                  Ir al trámite
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>

              {mostrarSugerencias && (
                <div className="text-left text-[#0F294A]">
                  <BuscadorSugerenciasDropdown
                    busqueda={busqueda}
                    resultados={resultadosInstantaneos}
                    indiceActivo={indiceActivo}
                    onIndiceChange={setIndiceActivo}
                    onSeleccionar={onAbrirTramite}
                  />
                </div>
              )}

              {avisoSinResultado && !mostrarSugerencias && (
                <p className="mt-2.5 text-xs font-medium text-amber-300">
                  No encontramos una coincidencia directa para «{busqueda}». Selecciona una sugerencia o explora el catálogo inferior.
                </p>
              )}
            </div>
          ) : (
            <form
              onSubmit={onRastrearSubmit}
              className="flex items-center rounded-2xl border border-slate-200 bg-white p-2 shadow-lg focus-within:ring-2 focus-within:ring-blue-400"
            >
              <QrCode aria-hidden="true" className="ml-3 h-5 w-5 shrink-0 text-slate-400" />
              <label htmlFor="codigo-expediente-rastreo" className="sr-only">
                Código de expediente TVE para rastrear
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
                placeholder="Ej. TVE-2026-SAIME-DC-000001 o código de verificación"
                className="min-w-0 flex-1 bg-transparent px-3 py-3 font-mono text-sm text-[#0F294A] placeholder:font-sans placeholder:text-slate-400 focus:outline-none sm:text-base"
              />
              <button
                type="submit"
                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#1D4ED8] px-5 py-3 text-xs font-semibold text-white transition hover:bg-blue-700 sm:text-sm"
              >
                {codigoRastreo.trim() ? "Verificar" : "Mi Panel"}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          )}
        </div>

        {/* Enlace de recuperación + Marquee deslizante de accesos rápidos */}
        <div className="mt-5">
          <Link
            href="/recuperar"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-300 hover:text-amber-200 hover:underline sm:text-sm"
          >
            <LifeBuoy className="h-4 w-4" />
            ¿Perdiste un documento o tu plantel cerró?
          </Link>

          <div
            className="marquee-container relative mt-5 overflow-hidden"
            style={{
              maskImage:
                "linear-gradient(to right, transparent, black 8%, black 92%, transparent)",
              WebkitMaskImage:
                "linear-gradient(to right, transparent, black 8%, black 92%, transparent)",
            }}
            aria-label="Accesos rápidos a trámites frecuentes"
          >
            <div className="marquee-track gap-2.5">
              {[...SUGERENCIAS_RAPIDAS, ...SUGERENCIAS_RAPIDAS].map((item, idx) => (
                <button
                  key={`${item.slug}-${idx}`}
                  type="button"
                  onClick={() => onAbrirTramite(item.slug)}
                  className="shrink-0 whitespace-nowrap rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-medium text-slate-100 transition hover:border-white/30 hover:bg-white/20"
                >
                  {item.etiqueta}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
