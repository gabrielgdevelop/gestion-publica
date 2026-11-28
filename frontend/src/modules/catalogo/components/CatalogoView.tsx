"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { ChevronUp, MoreHorizontal } from "lucide-react";
import { SESION_EVENTO, hidratarSesion, obtenerUsuarioActual } from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import type { TramiteResumen } from "../types/catalogo.types";
import { coincideBusqueda } from "../utils/busquedaCatalogo";
import { CatalogoHeroBuscador } from "./CatalogoHeroBuscador";
import { TramiteCard } from "./TramiteCard";

interface CatalogoViewProps {
  tramitesIniciales: TramiteResumen[];
}

export function CatalogoView({ tramitesIniciales }: CatalogoViewProps) {
  const router = useRouter();
  const [busqueda, setBusqueda] = useState("");
  const [categoriaActiva, setCategoriaActiva] = useState<string>("Todas");
  const [enteActivo, setEnteActivo] = useState<string>("Todos");
  const [codigoRastreo, setCodigoRastreo] = useState("");
  const [verTodosEntesMovil, setVerTodosEntesMovil] = useState(false);
  const [verTodasCatsMovil, setVerTodasCatsMovil] = useState(false);

  const tramitesSeguros = useMemo(
    () => (Array.isArray(tramitesIniciales) ? tramitesIniciales : []),
    [tramitesIniciales]
  );

  const entesDisponibles = useMemo(
    () => [
      "Todos",
      ...Array.from(
        new Set(
          tramitesSeguros
            .map((t) => (t?.institucion?.siglas || "").trim().toUpperCase())
            .filter(Boolean)
        )
      ),
    ],
    [tramitesSeguros]
  );

  const tramitesDelEnte = useMemo(
    () =>
      tramitesSeguros.filter((t) => {
        if (enteActivo === "Todos") return true;
        return (t?.institucion?.siglas || "").trim().toUpperCase() === enteActivo;
      }),
    [tramitesSeguros, enteActivo]
  );

  const categoriasDisponibles = useMemo(
    () => [
      "Todas",
      ...Array.from(
        new Set(tramitesDelEnte.map((t) => (t?.categoria || "").trim()).filter(Boolean))
      ),
    ],
    [tramitesDelEnte]
  );

  const handleSeleccionarEnte = (ente: string) => {
    setEnteActivo(ente);
    if (ente !== "Todos" && categoriaActiva !== "Todas") {
      const existeCatEnEnte = tramitesSeguros.some(
        (t) =>
          (t?.institucion?.siglas || "").trim().toUpperCase() === ente &&
          (t?.categoria || "").trim() === categoriaActiva
      );
      if (!existeCatEnEnte) {
        setCategoriaActiva("Todas");
      }
    }
  };

  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioActual());
    sincronizar();
    hidratarSesion().then(setUsuario);
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => window.removeEventListener(SESION_EVENTO, sincronizar);
  }, []);

  const handleRastrear = (e: React.FormEvent) => {
    e.preventDefault();
    const limpio = codigoRastreo.trim();
    if (!limpio) {
      if (usuario) {
        router.push("/mi-panel");
      } else {
        setMostrarAuth(true);
      }
      return;
    }
    router.push(`/verificar/${encodeURIComponent(limpio)}`);
  };

  const tramitesFiltrados = useMemo(
    () =>
      tramitesDelEnte.filter((t) => {
        const coincideTexto = coincideBusqueda(t, busqueda);
        const coincideCat =
          categoriaActiva === "Todas" || (t?.categoria || "").trim() === categoriaActiva;
        return coincideTexto && coincideCat;
      }),
    [tramitesDelEnte, busqueda, categoriaActiva]
  );

  return (
    <div className="pb-20">
      <a
        href="#catalogo-tramites"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-[#2563EB] focus:px-4 focus:py-2 focus:text-xs focus:font-semibold focus:text-white"
      >
        Saltar al catálogo de trámites
      </a>

      <CatalogoHeroBuscador
        tramites={tramitesSeguros}
        busqueda={busqueda}
        codigoRastreo={codigoRastreo}
        onBusquedaChange={setBusqueda}
        onCodigoRastreoChange={setCodigoRastreo}
        onAbrirTramite={(slug) => router.push(`/tramites/${slug}`)}
        onRastrearSubmit={handleRastrear}
      />

      <main
        id="catalogo-tramites"
        className="animate-fade-up mx-auto max-w-6xl px-4 pt-12 sm:px-6 lg:px-8"
        style={{ animationDelay: "140ms" }}
      >
        <div className="mb-6 flex flex-col gap-4 border-b border-slate-200/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-xl font-bold tracking-tight text-[#0F294A] sm:text-2xl">
              Trámites disponibles
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Selecciona tu trámite para consultar requisitos, subir tus documentos y seguir cada estado.
            </p>
          </div>

          <div
            className="flex flex-wrap items-center gap-1.5"
            role="group"
            aria-label="Filtrar por institución"
          >
            {entesDisponibles.map((ente, idx) => {
              const ocultoEnMovil = !verTodosEntesMovil && idx >= 3 && enteActivo !== ente;
              return (
                <button
                  key={ente}
                  type="button"
                  aria-pressed={enteActivo === ente}
                  onClick={() => handleSeleccionarEnte(ente)}
                  className={`${
                    ocultoEnMovil ? "hidden sm:inline-flex" : "inline-flex"
                  } items-center rounded-full border px-3.5 py-1.5 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] ${
                    enteActivo === ente
                      ? "border-[#2563EB]/30 bg-[#2563EB]/10 text-[#2563EB]"
                      : "border-slate-200/80 bg-white text-slate-600 hover:border-slate-300 hover:text-[#0F294A]"
                  }`}
                >
                  {ente}
                </button>
              );
            })}
            {entesDisponibles.length > 3 && (
              <button
                type="button"
                onClick={() => setVerTodosEntesMovil((v) => !v)}
                aria-expanded={verTodosEntesMovil}
                aria-label={verTodosEntesMovil ? "Ver menos instituciones" : "Ver más instituciones"}
                className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-[#0F294A] sm:hidden"
              >
                {verTodosEntesMovil ? (
                  <>
                    <ChevronUp className="h-3.5 w-3.5" />
                    Menos
                  </>
                ) : (
                  <MoreHorizontal className="h-4 w-4" />
                )}
              </button>
            )}
          </div>
        </div>

        <div className="mb-7 flex flex-wrap items-center justify-between gap-3">
          <div
            className="flex flex-wrap items-center gap-1.5"
            role="group"
            aria-label="Filtrar por categoría"
          >
            {categoriasDisponibles.map((cat, idx) => {
              const ocultoEnMovil = !verTodasCatsMovil && idx >= 3 && categoriaActiva !== cat;
              return (
                <button
                  key={cat}
                  type="button"
                  aria-pressed={categoriaActiva === cat}
                  onClick={() => setCategoriaActiva(cat)}
                  className={`${
                    ocultoEnMovil ? "hidden sm:inline-flex" : "inline-flex"
                  } items-center rounded-full px-4 py-1.5 text-sm font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] ${
                    categoriaActiva === cat
                      ? "bg-[#2563EB] text-white shadow-[0_4px_12px_rgba(37,99,235,0.24)]"
                      : "text-slate-600 hover:bg-white hover:text-[#0F294A]"
                  }`}
                >
                  {cat}
                </button>
              );
            })}
            {categoriasDisponibles.length > 3 && (
              <button
                type="button"
                onClick={() => setVerTodasCatsMovil((v) => !v)}
                aria-expanded={verTodasCatsMovil}
                aria-label={verTodasCatsMovil ? "Ver menos categorías" : "Ver más categorías"}
                className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-[#0F294A] sm:hidden"
              >
                {verTodasCatsMovil ? (
                  <>
                    <ChevronUp className="h-3.5 w-3.5" />
                    Menos
                  </>
                ) : (
                  <MoreHorizontal className="h-4 w-4" />
                )}
              </button>
            )}
          </div>

          <span className="text-xs font-medium text-slate-400" aria-live="polite">
            {tramitesFiltrados.length}{" "}
            {tramitesFiltrados.length === 1 ? "trámite disponible" : "trámites disponibles"}
          </span>
        </div>

        {tramitesFiltrados.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-200 bg-white py-14 text-center">
            <p className="text-sm font-semibold text-[#0F294A]">
              No encontramos trámites para «{busqueda || enteActivo}»
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Prueba limpiando los filtros o seleccionando otra institución.
            </p>
            <button
              type="button"
              onClick={() => {
                setBusqueda("");
                setEnteActivo("Todos");
                setCategoriaActiva("Todas");
              }}
              className="mt-4 inline-flex items-center rounded-full border border-slate-200 bg-slate-50 px-4 py-1.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-100"
            >
              Limpiar filtros
            </button>
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {tramitesFiltrados.map((tramite) => (
              <TramiteCard key={tramite.id} tramite={tramite} />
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
          router.push("/mi-panel");
        }}
      />
    </div>
  );
}
