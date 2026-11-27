"use client";

import {
  AlertCircle,
  Building2,
  CheckCircle2,
  GitBranch,
  Loader2,
  QrCode,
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

export function BackofficeView() {
  const s = useBackofficeState();

  if (!s.usuario) {
    return (
      <main className="mx-auto max-w-xl px-4 py-20 text-center">
        <ShieldCheck className="mx-auto h-10 w-10 text-[#2563EB]" />
        <h1 className="mt-4 text-2xl font-bold text-[#0F294A]">Backoffice Institucional</h1>
        <p className="mt-2 text-sm text-slate-600">
          Ingresa con tu correo oficial para auditar expedientes de tu entidad, verificar códigos QR en taquilla y versionar trámites.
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

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-[#2563EB]">
              <ShieldCheck className="h-3.5 w-3.5" />
              Backoffice Multi-Institucional
            </span>
            <h1 className="mt-2 text-2xl font-bold tracking-tight text-[#0F294A]">
              Operación de Expedientes y Taquilla
            </h1>
            <div className="mt-2 flex flex-wrap gap-2">
              {s.usuario.asignaciones?.map((asig) => (
                <span
                  key={asig.id}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-[#0F294A]"
                >
                  <Building2 className="h-3.5 w-3.5 text-[#2563EB]" />
                  {asig.institucion.siglas} · {asig.rol.nombre}
                  {asig.sede && <span className="text-slate-400">({asig.sede.nombre})</span>}
                </span>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => s.setTab("expedientes")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                s.tab === "expedientes" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
              }`}
            >
              <QrCode className="h-3.5 w-3.5" />
              Expedientes ({s.solicitudes.length})
            </button>
            <button
              type="button"
              onClick={() => s.setTab("outbox")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                s.tab === "outbox" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
              }`}
            >
              <Server className="h-3.5 w-3.5" />
              Monitor Outbox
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
                Versionar Trámites
              </button>
            )}
          </div>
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

          {s.cargando ? (
            <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
              <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
              Consultando expedientes de tu competencia...
            </div>
          ) : s.solicitudes.length === 0 ? (
            <div className="mt-6 rounded-3xl border border-dashed border-slate-300 bg-white py-16 text-center">
              <p className="text-sm font-bold text-[#0F294A]">
                No hay expedientes que coincidan con tu filtro
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Solo visualizas expedientes correspondientes a tu institución asignada.
              </p>
            </div>
          ) : (
            <div className="mt-6 grid gap-6 lg:grid-cols-12">
              <div className="space-y-2.5 lg:col-span-4">
                {s.solicitudes.map((sol) => {
                  const colorTarjeta: Record<string, string> = {
                    slate: "border-l-slate-400 bg-slate-50/80",
                    amber: "border-l-amber-500 bg-amber-50/60",
                    blue: "border-l-blue-500 bg-blue-50/60",
                    rose: "border-l-rose-500 bg-rose-50/60",
                    red: "border-l-red-500 bg-red-50/60",
                    sky: "border-l-sky-500 bg-sky-50/60",
                    indigo: "border-l-indigo-500 bg-indigo-50/60",
                    emerald: "border-l-emerald-600 bg-emerald-50/60",
                  };
                  const tono = colorTarjeta[sol.estado_actual.color_ui] || colorTarjeta.slate;
                  return (
                  <button
                    key={sol.id}
                    type="button"
                    onClick={() => s.setActivaId(sol.id)}
                    className={`w-full rounded-2xl border border-l-4 p-4 text-left transition ${tono} ${
                      s.activa?.id === sol.id
                        ? "border-slate-400 ring-2 ring-[#0F294A]/15"
                        : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-bold text-[#0F294A]">
                        {sol.codigo_expediente}
                      </span>
                      <span className="text-[11px] font-semibold text-slate-400">
                        {sol.institucion}
                      </span>
                    </div>
                    <p className="mt-1 text-xs font-bold text-[#0F294A]">{sol.tramite_titulo}</p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {sol.solicitante.nombre} ({sol.solicitante.documento})
                    </p>
                    <div className="mt-2.5">
                      <EstadoBadge
                        codigo={sol.estado_actual.codigo}
                        nombre={sol.estado_actual.nombre}
                        colorUi={sol.estado_actual.color_ui}
                      />
                    </div>
                  </button>
                  );
                })}
              </div>

              {s.activa && (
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
                  onError={s.setError}
                />
              )}
            </div>
          )}
        </>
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
