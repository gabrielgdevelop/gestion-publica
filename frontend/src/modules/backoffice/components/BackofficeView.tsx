"use client";

import { useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  GitBranch,
  Inbox,
  Loader2,
  Server,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { useBackofficeState } from "../hooks/useBackofficeState";
import { BackofficeExpedienteDetalle } from "./BackofficeExpedienteDetalle";
import { BackofficeFiltros } from "./BackofficeFiltros";
import { BackofficeOutboxPanel } from "./BackofficeOutboxPanel";
import { BackofficeVersionadoPanel } from "./BackofficeVersionadoPanel";

type SubFiltroBandeja = "pendientes" | "todas" | "cerradas";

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
  const [subFiltro, setSubFiltro] = useState<SubFiltroBandeja>("pendientes");

  const solicitudesVisibles = useMemo(() => {
    if (subFiltro === "todas") return s.solicitudes;
    if (subFiltro === "cerradas") {
      return s.solicitudes.filter((sol) => sol.estado_actual.es_estado_final);
    }
    return s.solicitudes.filter((sol) => !sol.estado_actual.es_estado_final);
  }, [s.solicitudes, subFiltro]);

  const totalPendientes = useMemo(
    () => s.solicitudes.filter((sol) => !sol.estado_actual.es_estado_final).length,
    [s.solicitudes]
  );
  const totalCerradas = s.solicitudes.length - totalPendientes;

  if (!s.usuario) {
    return (
      <main className="mx-auto max-w-xl px-4 py-20 text-center">
        <ShieldCheck className="mx-auto h-10 w-10 text-[#2563EB]" />
        <h1 className="mt-4 text-2xl font-bold text-[#0F294A]">Backoffice Institucional</h1>
        <p className="mt-2 text-sm text-slate-600">
          Ingresa con tu correo oficial para gestionar las solicitudes de tu entidad y atender
          expedientes en taquilla.
        </p>
        <button
          type="button"
          onClick={() => s.setMostrarAuth(true)}
          className="mt-6 rounded-xl bg-[#0F294A] px-5 py-3 text-sm font-semibold text-white"
        >
          Iniciar sesión de funcionario
        </button>
        <AuthGateModal
          abierto={s.mostrarAuth}
          onCerrar={() => s.setMostrarAuth(false)}
          onAutenticado={(u) => {
            s.setUsuario(u);
            s.setMostrarAuth(false);
          }}
        />
      </main>
    );
  }

  if (!s.usuario.es_funcionario) {
    return (
      <main className="mx-auto max-w-xl px-4 py-20 text-center">
        <ShieldAlert className="mx-auto h-10 w-10 text-amber-500" />
        <h1 className="mt-4 text-xl font-bold text-[#0F294A]">Acceso restringido a funcionarios</h1>
        <p className="mt-2 text-sm text-slate-600">
          Tu cuenta actual ({s.usuario.email}) opera en contexto{" "}
          <strong>{s.usuario.rol_contexto}</strong> y no posee asignaciones institucionales activas.
        </p>
      </main>
    );
  }

  const asignacionPrincipal = s.usuario.asignaciones?.[0];

  return (
    <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-8">
      {/* Cabecera operativa compacta (sin card gigante) */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-bold tracking-tight text-[#0F294A] sm:text-2xl">
              {s.tab === "expedientes"
                ? s.activa
                  ? "Atención de Expediente"
                  : "Bandeja de Solicitudes"
                : s.tab === "outbox"
                  ? "Monitor de Sincronización"
                  : "Versionado de Trámites"}
            </h1>
            {asignacionPrincipal && (
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-[#0F294A]">
                <Building2 className="h-3.5 w-3.5 text-[#2563EB]" />
                {asignacionPrincipal.institucion.siglas} · {asignacionPrincipal.rol.nombre}
              </span>
            )}
          </div>
          {asignacionPrincipal?.sede && (
            <p className="mt-0.5 text-xs text-slate-500">{asignacionPrincipal.sede.nombre}</p>
          )}
        </div>

        <div className="flex flex-wrap rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => {
              s.setTab("expedientes");
              s.setActivaId(null);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              s.tab === "expedientes" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
            }`}
          >
            <Inbox className="h-3.5 w-3.5" />
            Solicitudes ({s.solicitudes.length})
          </button>
          <button
            type="button"
            onClick={() => s.setTab("outbox")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              s.tab === "outbox" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
            }`}
          >
            <Server className="h-3.5 w-3.5" />
            Sincronización
          </button>
          {s.puedeVersionar && (
            <button
              type="button"
              onClick={() => s.setTab("versionado")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                s.tab === "versionado" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
              }`}
            >
              <GitBranch className="h-3.5 w-3.5" />
              Versionar
            </button>
          )}
        </div>
      </div>

      {s.error && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {s.error}
        </div>
      )}

      {s.mensajeExito && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {s.mensajeExito}
        </div>
      )}

      {s.tab === "expedientes" ? (
        s.activa ? (
          /* EXPERIENCIA 2: Espacio dedicado exclusivamente a atender y responder el expediente */
          <div className="mt-5">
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
              onAutogestionCompletada={s.recargarExpedienteActivo}
              onVolverBandeja={() => s.setActivaId(null)}
              onError={s.setError}
            />
          </div>
        ) : (
          /* EXPERIENCIA 1: Bandeja limpia de solicitudes para explorar, filtrar y elegir */
          <>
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

            {/* Sub-navegación rápida de la bandeja */}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                {(
                  [
                    ["pendientes", `Por atender (${totalPendientes})`],
                    ["todas", `Todas (${s.solicitudes.length})`],
                    ["cerradas", `Historial cerrado (${totalCerradas})`],
                  ] as const
                ).map(([id, etiqueta]) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => setSubFiltro(id)}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                      subFiltro === id
                        ? "bg-[#0F294A] text-white"
                        : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {etiqueta}
                  </button>
                ))}
              </div>
              <span className="text-xs text-slate-500">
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
                  {subFiltro === "pendientes" && s.solicitudes.length > 0
                    ? "Todas las solicitudes actuales están cerradas. Revisa la pestaña «Historial cerrado»."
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
                    const borde = colorBorde[sol.estado_actual.color_ui] || colorBorde.slate;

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
                              Solicitante: <strong className="text-slate-700">{sol.solicitante.nombre}</strong>{" "}
                              ({sol.solicitante.documento})
                            </span>
                            <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                              <Clock className="h-3 w-3" />
                              {formatearFechaCorta(sol.actualizado_en)}
                            </span>
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center">
                          <span className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F294A] px-4 py-2 text-xs font-semibold text-white transition group-hover:bg-[#2563EB]">
                            {sol.estado_actual.es_estado_final ? "Ver expediente" : "Atender"}
                            <ArrowRight className="h-3.5 w-3.5" />
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </>
        )
      ) : s.tab === "outbox" ? (
        <BackofficeOutboxPanel onError={s.setError} />
      ) : (
        <BackofficeVersionadoPanel
          tramitesEditables={s.tramitesEditables}
          onVersionadoExitoso={s.recargarTramites}
          onError={s.setError}
        />
      )}
    </main>
  );
}
