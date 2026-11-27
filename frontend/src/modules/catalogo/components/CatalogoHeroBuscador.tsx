"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, LifeBuoy, QrCode, Search, ShieldCheck, X } from "lucide-react";
import { apiFetch } from "@/core/api/apiClient";
import type { TramiteResumen } from "../types/catalogo.types";
import { SUGERENCIAS_RAPIDAS, buscarTramitesRankeados } from "../utils/busquedaCatalogo";
import { BuscadorSugerenciasDropdown } from "./BuscadorSugerenciasDropdown";

interface EstadoEnteItem {
  siglas: string;
  estado: "ONLINE" | "CONTINGENCIA_OUTBOX" | string;
  en_linea: boolean;
  detalle: string;
}

interface CatalogoHeroBuscadorProps {
  tramites: TramiteResumen[];
  busqueda: string;
  codigoRastreo: string;
  onBusquedaChange: (value: string) => void;
  onCodigoRastreoChange: (value: string) => void;
  onAbrirTramite: (slug: string) => void;
  onRastrearSubmit: (e: React.FormEvent) => void;
}

const ENTES_BADGES = [
  "SAIME",
  "SENIAT",
  "SAREN",
  "INTT",
  "SUNAVI_CAT",
  "SAPI",
  "RNC_MUN",
  "MPPE_CDCE",
];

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
  const [estadoEntes, setEstadoEntes] = useState<EstadoEnteItem[]>([]);

  useEffect(() => {
    let activo = true;
    apiFetch<{ bus_disponible: boolean; entes: EstadoEnteItem[] }>("/interoperabilidad/estado-entes/")
      .then((res) => {
        if (activo && Array.isArray(res.entes)) {
          setEstadoEntes(res.entes);
        }
      })
      .catch(() => {
        // Fallback silencioso: muestra la lista base
      });
    return () => {
      activo = false;
    };
  }, []);

  const entesMostrados: EstadoEnteItem[] =
    estadoEntes.length > 0
      ? estadoEntes
      : ENTES_BADGES.map((siglas) => ({
          siglas,
          estado: "ONLINE",
          en_linea: true,
          detalle: "Conectado vía bus HMAC-SHA256",
        }));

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
    <section className="border-b border-slate-200 bg-[#0F294A] px-4 py-12 text-white sm:px-6 sm:py-16">
      <div className="mx-auto max-w-4xl">
        <div
          className="flex flex-wrap items-center gap-2 text-[11px] font-semibold tracking-wide text-slate-300"
          aria-label="Estado de conectividad de entes federados"
        >
          {entesMostrados.map((ente) => (
            <span
              key={ente.siglas}
              title={`${ente.siglas}: ${ente.detalle}`}
              className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[10px] ${
                ente.en_linea
                  ? "border-white/15 bg-white/5 text-slate-200"
                  : "border-amber-400/40 bg-amber-500/15 text-amber-200"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  ente.en_linea ? "bg-emerald-400" : "animate-pulse bg-amber-400"
                }`}
                aria-hidden="true"
              />
              {ente.siglas}
            </span>
          ))}
        </div>

        <h1 className="mt-4 text-3xl font-bold tracking-tight text-white sm:text-4xl">
          {modoHero === "buscar"
            ? "Gestión Digital de Trámites Públicos"
            : "Seguimiento y Verificación de Expedientes"}
        </h1>

        <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-slate-300 sm:text-base">
          {modoHero === "buscar"
            ? "Consulta tus requisitos exactos por perfil legal, reutiliza documentos validados de tu Bóveda y verifica tu comprobante oficial con código QR."
            : "Ingresa tu código de expediente TVE-2026-... o tu token QR para consultar el estado en tiempo real."}
        </p>

        {/* Selector de modo sobrio */}
        <div
          role="tablist"
          aria-label="Modo de consulta"
          className="mt-6 inline-flex items-center gap-1 rounded-lg bg-white/10 p-1"
        >
          <button
            type="button"
            role="tab"
            aria-selected={modoHero === "buscar"}
            onClick={() => setModoHero("buscar")}
            className={`rounded-md px-4 py-1.5 text-xs font-semibold transition ${
              modoHero === "buscar"
                ? "bg-white text-[#0F294A]"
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
            className={`rounded-md px-4 py-1.5 text-xs font-semibold transition ${
              modoHero === "rastrear"
                ? "bg-white text-[#0F294A]"
                : "text-slate-200 hover:text-white"
            }`}
          >
            Rastrear expediente (TVE)
          </button>
        </div>

        {/* Buscador estructurado institucional */}
        <div className="relative mt-4">
          {modoHero === "buscar" ? (
            <div className="relative">
              <form
                onSubmit={handleBuscarSubmit}
                className="flex items-center rounded-xl border border-slate-200 bg-white p-1.5 shadow-sm focus-within:ring-2 focus-within:ring-blue-400"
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
                  className="min-w-0 flex-1 bg-transparent px-3 py-2.5 text-sm text-[#0F294A] placeholder:text-slate-400 focus:outline-none sm:text-base"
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
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[#1D4ED8] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700 sm:text-sm"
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
                <p className="mt-2 text-xs font-medium text-amber-300">
                  No encontramos una coincidencia directa para «{busqueda}». Selecciona una sugerencia o explora el catálogo inferior.
                </p>
              )}
            </div>
          ) : (
            <form
              onSubmit={onRastrearSubmit}
              className="flex items-center rounded-xl border border-slate-200 bg-white p-1.5 shadow-sm focus-within:ring-2 focus-within:ring-blue-400"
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
                placeholder="Ej. TVE-2026-SAIME-DC-000001"
                className="min-w-0 flex-1 bg-transparent px-3 py-2.5 font-mono text-sm text-[#0F294A] placeholder:font-sans placeholder:text-slate-400 focus:outline-none sm:text-base"
              />
              <button
                type="submit"
                className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[#1D4ED8] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700 sm:text-sm"
              >
                {codigoRastreo.trim() ? "Verificar" : "Mi Panel"}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          )}
        </div>

        {/* Accesos rápidos + Recuperación de documentos */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {SUGERENCIAS_RAPIDAS.map((item) => (
              <button
                key={item.slug}
                type="button"
                onClick={() => onAbrirTramite(item.slug)}
                className="rounded-lg border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-medium text-slate-100 transition hover:bg-white/20"
              >
                {item.etiqueta}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs font-semibold">
            <Link
              href="/recuperar"
              className="inline-flex items-center gap-1.5 text-amber-300 hover:text-amber-200 hover:underline"
            >
              <LifeBuoy className="h-3.5 w-3.5" />
              ¿Perdiste un documento o tu plantel cerró?
            </Link>
            <span className="inline-flex items-center gap-1.5 text-slate-300">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              Sello criptográfico SHA-256 + QR
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
