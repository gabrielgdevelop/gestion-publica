"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Search,
  ArrowRight,
  Building2,
  Clock,
  FileSearch,
  ShieldCheck,
  QrCode,
  FolderKanban,
  HelpCircle,
} from "lucide-react";
import { SESION_EVENTO, obtenerUsuarioGuardado } from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import type { CategoriaTramite, TramiteResumen } from "../types/catalogo.types";

const CATEGORIAS: ("Todas" | CategoriaTramite)[] = [
  "Todas",
  "Identidad",
  "Tributario",
  "Registros",
];

const ENTES_BASE = ["Todos", "SAIME", "SAREN", "SENIAT"] as const;

const SUGERENCIAS_RAPIDAS = [
  "Renovar cédula",
  "Pasaporte SAIME",
  "Actualizar RIF",
  "Solvencia SENIAT",
  "Título SAREN",
  "Acta Mercantil",
];

const CONECTORES = new Set(["de", "del", "la", "las", "el", "los", "mi", "mis", "para", "en", "o", "y"]);

function normalizar(texto: string): string {
  return texto
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();
}

function coincideBusqueda(tramite: TramiteResumen, query: string): boolean {
  const limpio = normalizar(query);
  if (!limpio) return true;

  const base = normalizar(
    `${tramite.titulo} ${tramite.descripcionCorta} ${tramite.categoria} ${tramite.institucion.siglas} ${tramite.institucion.nombre} ${tramite.slug.replaceAll("-", " ")}`
  );

  if (base.includes(limpio)) return true;

  const tokens = limpio
    .split(/\s+/)
    .filter((tok) => tok.length > 1 && !CONECTORES.has(tok));

  if (tokens.length === 0) return true;

  return tokens.every((tok) => {
    const raiz = tok.length >= 6 ? tok.slice(0, tok.length - 2) : tok;
    return base.includes(tok) || base.includes(raiz);
  });
}

interface CatalogoViewProps {
  tramitesIniciales: TramiteResumen[];
}

export function CatalogoView({ tramitesIniciales }: CatalogoViewProps) {
  const router = useRouter();
  const [busqueda, setBusqueda] = useState("");
  const [categoriaActiva, setCategoriaActiva] = useState<"Todas" | CategoriaTramite>("Todas");
  const [enteActivo, setEnteActivo] = useState<(typeof ENTES_BASE)[number]>("Todos");
  const [codigoRastreo, setCodigoRastreo] = useState("");

  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioGuardado());
    sincronizar();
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

  const tramitesFiltrados = tramitesIniciales.filter((t) => {
    const coincideTexto = coincideBusqueda(t, busqueda);
    const coincideCat = categoriaActiva === "Todas" || t.categoria === categoriaActiva;
    const coincideEnte =
      enteActivo === "Todos" || t.institucion.siglas.toUpperCase() === enteActivo;
    return coincideTexto && coincideCat && coincideEnte;
  });

  return (
    <div className="pb-20">
      <a
        href="#catalogo-tramites"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#0F294A] focus:px-4 focus:py-2 focus:text-xs focus:font-semibold focus:text-white"
      >
        Saltar al catálogo de trámites
      </a>

      {/* Hero institucional limpio */}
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

        {/* Buscador principal */}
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
                onChange={(e) => setBusqueda(e.target.value)}
                placeholder="¿Qué necesitas hoy? Ej. «Renovar cédula», «RIF» o «Título SAREN»"
                className="w-full bg-transparent px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none sm:text-lg"
              />
              {busqueda && (
                <button
                  type="button"
                  onClick={() => setBusqueda("")}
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
                onClick={() => setBusqueda(item)}
                className="rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-600 transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:bg-blue-50/70 hover:text-[#0F294A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        {/* División clara: Ver / Rastrear tu trámite */}
        <div
          className="animate-fade-up mx-auto mt-8 max-w-3xl rounded-2xl border border-slate-200/90 bg-white/90 p-3.5 shadow-xs sm:p-4"
          style={{ animationDelay: "140ms" }}
        >
          <form
            onSubmit={handleRastrear}
            className="flex flex-col items-stretch justify-between gap-3 sm:flex-row sm:items-center"
          >
            <div className="flex items-center gap-2.5 text-left">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0F294A]/5 text-[#0F294A]">
                <FileSearch className="h-4 w-4" aria-hidden="true" />
              </div>
              <div>
                <p className="text-xs font-bold text-[#0F294A]">¿Ya iniciaste un trámite?</p>
                <p className="text-[11px] text-slate-500">
                  Consulta el estado con tu código de expediente o entra a tu panel personal.
                </p>
              </div>
            </div>

            <div className="flex flex-1 items-center gap-2 sm:max-w-md">
              <label htmlFor="codigo-expediente-rastreo" className="sr-only">
                Código de expediente para rastrear
              </label>
              <input
                id="codigo-expediente-rastreo"
                type="text"
                value={codigoRastreo}
                onChange={(e) => setCodigoRastreo(e.target.value)}
                placeholder="Ej. EXP-2026-SAIME-A1B2"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900 placeholder:text-slate-400 focus:border-[#2563EB] focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/15"
              />
              <button
                type="submit"
                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#0F294A] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] focus-visible:ring-offset-2"
              >
                <QrCode className="h-3.5 w-3.5" aria-hidden="true" />
                {codigoRastreo.trim() ? "Rastrear" : "Ver mi panel"}
              </button>
            </div>
          </form>
        </div>

        {/* Garantías sobrias + enlace a guía paso a paso */}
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

      {/* Catálogo Operativo */}
      <main
        id="catalogo-tramites"
        className="animate-fade-up mx-auto max-w-6xl px-4 pt-12 sm:px-6 lg:px-8"
        style={{ animationDelay: "160ms" }}
      >
        <div className="mb-6 flex flex-col gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-xl font-bold tracking-tight text-[#0F294A] sm:text-2xl">
              Trámites disponibles
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Selecciona el trámite para conocer tus recaudos, subir tu documentación y seguir cada estado en tu cuenta.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filtrar por institución">
            {ENTES_BASE.map((ente) => (
              <button
                key={ente}
                type="button"
                aria-pressed={enteActivo === ente}
                onClick={() => setEnteActivo(ente)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] ${
                  enteActivo === ente
                    ? "border-[#2563EB] bg-blue-50 text-[#2563EB]"
                    : "border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:text-[#0F294A]"
                }`}
              >
                {ente}
              </button>
            ))}
          </div>
        </div>

        <div className="mb-7 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtrar por categoría">
            {CATEGORIAS.map((cat) => (
              <button
                key={cat}
                type="button"
                aria-pressed={categoriaActiva === cat}
                onClick={() => setCategoriaActiva(cat)}
                className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] ${
                  categoriaActiva === cat
                    ? "bg-[#0F294A] text-white shadow-xs"
                    : "text-slate-600 hover:bg-slate-100 hover:text-[#0F294A]"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <span className="text-xs font-medium text-slate-500" aria-live="polite">
            {tramitesFiltrados.length}{" "}
            {tramitesFiltrados.length === 1 ? "trámite disponible" : "trámites disponibles"}
          </span>
        </div>

        {tramitesFiltrados.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white py-14 text-center">
            <p className="text-sm font-semibold text-slate-700">
              No encontramos trámites para «{busqueda || enteActivo}»
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Prueba limpiando los filtros o seleccionando SAIME, SAREN o SENIAT.
            </p>
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {tramitesFiltrados.map((tramite) => (
              <Link
                key={tramite.id}
                href={`/tramites/${tramite.slug}`}
                className="group flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-6 transition-all duration-300 hover:-translate-y-1 hover:border-blue-300 hover:shadow-lg hover:shadow-slate-200/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] focus-visible:ring-offset-2"
              >
                <div>
                  <div className="mb-4 flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-md bg-slate-100 px-2.5 py-1 text-xs font-bold text-[#0F294A] transition-colors group-hover:bg-blue-50">
                      <Building2
                        aria-hidden="true"
                        className="h-3.5 w-3.5 text-slate-500 group-hover:text-[#2563EB]"
                      />
                      {tramite.institucion.siglas}
                    </span>
                    <span className="text-xs font-medium text-slate-500">
                      {tramite.categoria}
                    </span>
                  </div>

                  <h3 className="text-lg font-bold tracking-tight text-[#0F294A] transition-colors group-hover:text-[#2563EB]">
                    {tramite.titulo}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {tramite.descripcionCorta}
                  </p>

                  {tramite.tiempo_estimado && (
                    <div className="mt-4 flex items-center gap-3 text-xs text-slate-500">
                      <span className="inline-flex items-center gap-1">
                        <Clock aria-hidden="true" className="h-3.5 w-3.5 text-slate-400" />
                        {tramite.tiempo_estimado}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        {tramite.version}
                      </span>
                    </div>
                  )}
                </div>

                <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4 text-sm font-semibold text-[#2563EB]">
                  <span>Iniciar o consultar trámite</span>
                  <ArrowRight
                    aria-hidden="true"
                    className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1.5"
                  />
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
          router.push("/mi-panel");
        }}
      />
    </div>
  );
}
