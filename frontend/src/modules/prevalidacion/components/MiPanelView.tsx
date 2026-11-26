"use client";

import Link from "next/link";
import { AlertCircle, Loader2, Plus, RefreshCw } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { useMiPanelState } from "../hooks/useMiPanelState";
import { ExpedienteCitaCard } from "./ExpedienteCitaCard";
import { ExpedienteDocumentosCard } from "./ExpedienteDocumentosCard";
import { ExpedienteHistorialCard } from "./ExpedienteHistorialCard";
import { ExpedienteProgresoEstados } from "./ExpedienteProgresoEstados";
import { MiUbicacionBanner } from "./MiUbicacionBanner";

function formatearFechaCorta(iso: string): string {
  try {
    return new Date(iso).toLocaleString("es-VE", { dateStyle: "medium", timeStyle: "short" });
  } catch {
    return iso;
  }
}

export function MiPanelView() {
  const s = useMiPanelState();

  if (!s.usuario && !s.cargando) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-20 text-center">
        <h1 className="text-2xl font-bold text-[#0F294A]">Panel de Expedientes</h1>
        <p className="mt-2 text-sm text-slate-600">
          Inicia sesión para consultar el seguimiento en tiempo real de tus trámites, subsanar observaciones y descargar tus comprobantes QR.
        </p>
        <button
          type="button"
          onClick={() => s.setMostrarAuth(true)}
          className="mt-6 rounded-xl bg-[#2563EB] px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700"
        >
          Iniciar sesión
        </button>
        <AuthGateModal
          abierto={s.mostrarAuth}
          onCerrar={() => s.setMostrarAuth(false)}
          onAutenticado={(u) => {
            s.setUsuario(u);
            s.setMostrarAuth(false);
            s.cargarSolicitudes();
          }}
        />
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl">
            Mis Expedientes y Seguimiento
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Seguimiento paso a paso de tus solicitudes ciudadanas y empresariales.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={s.cargarSolicitudes}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Actualizar estados
          </button>
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            Nuevo trámite
          </Link>
        </div>
      </div>

      {s.usuario && <MiUbicacionBanner usuario={s.usuario} onUsuarioActualizado={s.setUsuario} />}

      {s.error && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {s.error}
        </div>
      )}

      {s.cargando ? (
        <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
          Cargando tus expedientes...
        </div>
      ) : s.solicitudes.length === 0 ? (
        <div className="mt-8 rounded-3xl border border-dashed border-slate-300 bg-white py-16 text-center">
          <p className="text-base font-bold text-[#0F294A]">Aún no tienes expedientes activos</p>
          <p className="mt-1 text-sm text-slate-500">
            Explora el catálogo e inicia tu primer trámite en línea.
          </p>
          <Link
            href="/"
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-2.5 text-xs font-semibold text-white"
          >
            Explorar catálogo de trámites
          </Link>
        </div>
      ) : (
        <div className="mt-6 grid gap-6 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-4">
            {s.solicitudes.map((sol) => (
              <button
                key={sol.id}
                type="button"
                onClick={() => s.setSeleccionadaId(sol.id)}
                className={`w-full rounded-2xl border p-4 text-left transition ${
                  s.activa?.id === sol.id
                    ? "border-[#2563EB] bg-blue-50/40 shadow-sm ring-2 ring-blue-500/15"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-[#0F294A]">
                    {sol.codigo_expediente}
                  </span>
                  <span className="text-[11px] font-semibold text-slate-400">
                    {sol.institucion}
                  </span>
                </div>
                <p className="mt-1.5 text-sm font-bold text-[#0F294A]">{sol.tramite_titulo}</p>
                <div className="mt-3 flex items-center justify-between gap-2">
                  <EstadoBadge
                    codigo={sol.estado_actual.codigo}
                    nombre={sol.estado_actual.nombre}
                    colorUi={sol.estado_actual.color_ui}
                  />
                  <span className="text-[10px] text-slate-400">
                    {formatearFechaCorta(sol.actualizado_en)}
                  </span>
                </div>
              </button>
            ))}
          </div>

          {s.activa && (
            <div className="space-y-5 lg:col-span-8">
              <ExpedienteProgresoEstados solicitud={s.activa} />
              <QrExpedienteCard
                codigoExpediente={s.activa.codigo_expediente}
                qrTokenHash={s.activa.qr_token_hash}
                tramiteTitulo={s.activa.tramite_titulo}
                institucionSiglas={s.activa.institucion}
              />
              <ExpedienteCitaCard
                solicitud={s.activa}
                sedes={s.sedes}
                sedeId={s.sedeId}
                fechaCita={s.fechaCita}
                bloqueHorario={s.bloqueHorario}
                agendando={s.agendando}
                onSedeChange={s.setSedeId}
                onFechaChange={s.setFechaCita}
                onBloqueChange={s.setBloqueHorario}
                onSubmit={s.handleAgendarCita}
              />
              <ExpedienteDocumentosCard
                solicitud={s.activa}
                subiendoDocId={s.subiendoDocId}
                onSubirReemplazo={s.handleSubirReemplazo}
                onError={s.setError}
              />
              <ExpedienteHistorialCard solicitud={s.activa} />
            </div>
          )}
        </div>
      )}
    </main>
  );
}
