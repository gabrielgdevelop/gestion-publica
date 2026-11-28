"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Loader2,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { InvestigacionesPanel } from "@/modules/master/components/InvestigacionesPanel";
import { MasterPanel } from "@/modules/master/components/MasterPanel";
import { useBackofficeState } from "../hooks/useBackofficeState";
import { BackofficeExpedienteDetalle } from "./BackofficeExpedienteDetalle";
import { BackofficeFiltros } from "./BackofficeFiltros";
import { BackofficeOutboxPanel } from "./BackofficeOutboxPanel";
import { BackofficeSidebar, TEMA_BACKOFFICE } from "./BackofficeSidebar";
import { BackofficeVersionadoPanel } from "./BackofficeVersionadoPanel";

type SubFiltroBandeja = "todos" | "sin_procesar" | "en_curso" | "finalizados";

const ESTADOS_SIN_PROCESAR_BO = new Set(["BORRADOR", "PENDIENTE_PAGO"]);

function formatearFechaCorta(iso: string): string {
  try {
    return new Date(iso).toLocaleString("es-VE", {
      dateStyle: "short",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}

export function BackofficeView() {
  const s = useBackofficeState();
  const [subFiltro, setSubFiltro] = useState<SubFiltroBandeja>("todos");

  const totalSinProcesar = useMemo(
    () =>
      s.solicitudes.filter((sol) => ESTADOS_SIN_PROCESAR_BO.has(sol.estado_actual.codigo)).length,
    [s.solicitudes]
  );
  const totalEnCurso = useMemo(
    () =>
      s.solicitudes.filter(
        (sol) =>
          !sol.estado_actual.es_estado_final &&
          !ESTADOS_SIN_PROCESAR_BO.has(sol.estado_actual.codigo)
      ).length,
    [s.solicitudes]
  );
  const totalPendientes = useMemo(
    () => s.solicitudes.filter((sol) => !sol.estado_actual.es_estado_final).length,
    [s.solicitudes]
  );
  const totalCerradas = s.solicitudes.length - totalPendientes;

  const solicitudesVisibles = useMemo(() => {
    if (subFiltro === "todos") return s.solicitudes;
    if (subFiltro === "sin_procesar") {
      return s.solicitudes.filter((sol) => ESTADOS_SIN_PROCESAR_BO.has(sol.estado_actual.codigo));
    }
    if (subFiltro === "finalizados") {
      return s.solicitudes.filter((sol) => sol.estado_actual.es_estado_final);
    }
    return s.solicitudes.filter(
      (sol) =>
        !sol.estado_actual.es_estado_final &&
        !ESTADOS_SIN_PROCESAR_BO.has(sol.estado_actual.codigo)
    );
  }, [s.solicitudes, subFiltro]);

  if (!s.usuario && !s.cargando) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center bg-[#F8FAFC] px-4 text-center">
        <div className="max-w-md rounded-3xl border border-slate-200/80 bg-white p-8 shadow-xs">
          <ShieldCheck className="mx-auto h-10 w-10 text-[#2563EB]" />
          <h1 className="mt-4 text-2xl font-bold text-[#0F294A]">Backoffice Institucional</h1>
          <p className="mt-2 text-sm text-slate-600">
            Ingresa con tu correo oficial para gestionar las solicitudes de tu entidad y atender
            expedientes en taquilla.
          </p>
          <div className="mt-6 flex flex-col gap-2.5 sm:flex-row sm:justify-center">
            <button
              type="button"
              onClick={() => s.setMostrarAuth(true)}
              className="rounded-full bg-[#0F294A] px-6 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
            >
              Iniciar sesión de funcionario
            </button>
            <Link
              href="/"
              className="inline-flex items-center justify-center gap-1.5 rounded-full border border-slate-200 px-5 py-3 text-sm font-semibold text-[#0F294A] hover:bg-slate-50"
            >
              <ArrowLeft className="h-4 w-4" />
              Volver al portal
            </Link>
          </div>
        </div>
        <AuthGateModal
          abierto={s.mostrarAuth}
          onCerrar={() => s.setMostrarAuth(false)}
          onAutenticado={(u) => {
            s.setUsuario(u);
            s.setMostrarAuth(false);
          }}
        />
      </div>
    );
  }

  if (!s.usuario) {
    return (
      <div className="flex min-h-dvh items-center justify-center gap-2 bg-[#F8FAFC] text-sm text-slate-500">
        <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
        Cargando espacio institucional...
      </div>
    );
  }

  if (!s.usuario.es_funcionario) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center bg-[#F8FAFC] px-4 text-center">
        <div className="max-w-md rounded-3xl border border-slate-200 bg-white p-8 shadow-xs">
          <ShieldAlert className="mx-auto h-10 w-10 text-amber-500" />
          <h1 className="mt-4 text-xl font-bold text-[#0F294A]">
            Acceso restringido a funcionarios
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Tu cuenta actual ({s.usuario.email}) no posee asignaciones institucionales activas.
          </p>
          <Link
            href="/"
            className="mt-6 inline-flex items-center gap-1.5 rounded-full bg-[#0F294A] px-5 py-2.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <ArrowLeft className="h-4 w-4" />
            Volver al portal
          </Link>
        </div>
      </div>
    );
  }

  const temaActual = TEMA_BACKOFFICE[s.tab];
  const asignacionPrincipal = s.usuario.asignaciones?.[0];

  return (
    <div
      className={`flex min-h-dvh flex-col transition-colors duration-500 ease-out lg:flex-row ${temaActual.fondoCanvas}`}
    >
      <BackofficeSidebar
        usuario={s.usuario}
        seccionActiva={s.tab}
        totalPendientes={totalPendientes}
        puedeVersionar={s.puedeVersionar}
        esInspector={s.esInspector}
        esMaster={s.esMaster}
        onCambiarSeccion={(nueva) => {
          s.setTab(nueva);
          if (nueva === "expedientes") s.setActivaId(null);
        }}
      />

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 lg:px-10 lg:py-9">
        <div className="mx-auto max-w-6xl">
          {s.error && (
            <div className="mb-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {s.error}
            </div>
          )}

          {s.mensajeExito && (
            <div className="mb-4 flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              {s.mensajeExito}
            </div>
          )}

          {s.tab === "expedientes" && (
            s.activa ? (
              <BackofficeExpedienteDetalle
                solicitud={s.activa}
                puedeAprobarDocs={s.puedeAprobarDocs}
                puedeAutogestionEjecutiva={s.puedeAutogestionEjecutiva}
                notaEstado={s.notaEstado}
                notasDoc={s.notasDoc}
                procesandoId={s.procesandoId}
                onNotaEstadoChange={s.setNotaEstado}
                onNotaDocChange={(docId, value) =>
                  s.setNotasDoc((prev) => ({ ...prev, [docId]: value }))
                }
                onCambiarEstado={s.handleCambiarEstado}
                onRevisarDoc={s.handleRevisarDoc}
                onVerificarPago={s.handleVerificarPago}
                esSuperior={s.esSuperior}
                sedesCita={s.sedesCita}
                onAgendarCita={s.handleAgendarCitaBackoffice}
                onAutorizarCitaSuperior={s.handleAutorizarCitaSuperior}
                onAutogestionCompletada={s.recargarExpedienteActivo}
                onVolverBandeja={() => s.setActivaId(null)}
                onError={s.setError}
              />
            ) : (
              <div className="animate-step-enter">
                <div className="border-b border-slate-200/80 pb-4">
                  <h1 className="text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl">
                    Bandeja de Solicitudes
                  </h1>
                  <p className="mt-1 text-sm text-slate-500">
                    {asignacionPrincipal
                      ? `${asignacionPrincipal.institucion.nombre}${asignacionPrincipal.sede ? ` · ${asignacionPrincipal.sede.nombre}` : ""}`
                      : "Selecciona una solicitud para revisarla y responder al ciudadano."}
                  </p>
                </div>

                <BackofficeFiltros
                  busqueda={s.busqueda}
                  filtroEstado={s.filtroEstado}
                  filtroTipoEntidad={s.filtroTipoEntidad}
                  esAdminGlobal={s.esAdminGlobal}
                  tiposEntidad={s.tiposEntidad}
                  onBusquedaChange={s.setBusqueda}
                  onEstadoChange={s.setFiltroEstado}
                  onTipoEntidadChange={s.setFiltroTipoEntidad}
                  onBuscar={s.cargarBandeja}
                />

                <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:items-center">
                    {(
                      [
                        ["todos", `Todos (${s.solicitudes.length})`],
                        ["sin_procesar", `Sin procesar (${totalSinProcesar})`],
                        ["en_curso", `En curso (${totalEnCurso})`],
                        ["finalizados", `Finalizados (${totalCerradas})`],
                      ] as const
                    ).map(([id, etiqueta]) => (
                      <button
                        key={id}
                        type="button"
                        onClick={() => setSubFiltro(id)}
                        className={`rounded-xl px-4 py-2.5 text-center text-sm font-semibold transition sm:rounded-full ${
                          subFiltro === id
                            ? "bg-[#0F294A] text-white shadow-xs"
                            : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        {etiqueta}
                      </button>
                    ))}
                  </div>
                  <span className="hidden text-xs text-slate-500 lg:inline">
                    Haz clic en una solicitud para abrir su espacio de atención.
                  </span>
                </div>

                {s.cargando ? (
                  <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
                    <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
                    Cargando solicitudes de tu institución...
                  </div>
                ) : solicitudesVisibles.length === 0 ? (
                  <div className="mt-5 rounded-2xl border border-dashed border-slate-300 bg-white py-16 text-center">
                    <p className="text-sm font-bold text-[#0F294A]">
                      No hay solicitudes en esta vista
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {subFiltro !== "todos" && s.solicitudes.length > 0
                        ? "Prueba cambiando el filtro superior para ver los demás expedientes."
                        : "Prueba ajustando tu búsqueda o los filtros de estado."}
                    </p>
                  </div>
                ) : (
                  <div className="mt-4 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
                    <div className="divide-y divide-slate-100">
                      {solicitudesVisibles.map((sol) => {
                        const colorBorde: Record<string, string> = {
                          slate: "border-l-slate-400",
                          amber: "border-l-amber-500",
                          blue: "border-l-blue-500",
                          rose: "border-l-rose-500",
                          red: "border-l-red-500",
                          sky: "border-l-sky-500",
                          indigo: "border-l-indigo-500",
                          emerald: "border-l-emerald-600",
                        };
                        const borde =
                          colorBorde[sol.estado_actual.color_ui] || colorBorde.slate;

                        return (
                          <div
                            key={sol.id}
                            onClick={() => s.setActivaId(sol.id)}
                            role="button"
                            tabIndex={0}
                            onKeyDown={(e) => {
                              if (e.key === "Enter" || e.key === " ") {
                                e.preventDefault();
                                s.setActivaId(sol.id);
                              }
                            }}
                            className={`group flex cursor-pointer flex-col gap-3 border-l-4 px-5 py-4 transition hover:bg-slate-50/90 sm:flex-row sm:items-center sm:justify-between ${borde}`}
                          >
                            <div className="min-w-0 flex-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="font-mono text-xs font-bold text-[#2563EB]">
                                  {sol.codigo_expediente}
                                </span>
                                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-slate-600">
                                  {sol.institucion}
                                </span>
                                <EstadoBadge
                                  codigo={sol.estado_actual.codigo}
                                  nombre={sol.estado_actual.nombre}
                                  colorUi={sol.estado_actual.color_ui}
                                />
                              </div>
                              <p className="mt-1.5 text-sm font-bold text-[#0F294A] group-hover:text-[#2563EB]">
                                {sol.tramite_titulo}
                              </p>
                              <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                                <span>
                                  Solicitante:{" "}
                                  <strong className="text-slate-700">
                                    {sol.solicitante.nombre}
                                  </strong>{" "}
                                  ({sol.solicitante.documento})
                                </span>
                                <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                                  <Clock className="h-3 w-3" />
                                  {formatearFechaCorta(sol.actualizado_en)}
                                </span>
                              </div>
                            </div>

                            <div className="flex shrink-0 items-center">
                              <span className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#0F294A] px-4 py-2.5 text-sm font-semibold text-white transition group-hover:bg-[#2563EB] sm:w-auto sm:py-2 sm:text-xs">
                                {sol.estado_actual.es_estado_final
                                  ? "Ver expediente"
                                  : "Atender"}
                                <ArrowRight className="h-3.5 w-3.5" />
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            )
          )}

          {s.tab === "outbox" && <BackofficeOutboxPanel onError={s.setError} />}

          {s.tab === "versionado" && (
            <BackofficeVersionadoPanel
              tramitesEditables={s.tramitesEditables}
              onVersionadoExitoso={s.recargarTramites}
              onError={s.setError}
            />
          )}

          {s.tab === "auditoria" && <InvestigacionesPanel />}

          {s.tab === "master" && <MasterPanel />}
        </div>
      </main>
    </div>
  );
}
