"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, Loader2, Plus, RefreshCw } from "lucide-react";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { useMiPanelState } from "../hooks/useMiPanelState";
import { CuentaInfoPersonalPanel } from "./CuentaInfoPersonalPanel";
import { CuentaSeguridadPanel } from "./CuentaSeguridadPanel";
import { CuentaSidebar, TEMA_SECCION, type SeccionCuenta } from "./CuentaSidebar";
import { ExpedienteCitaCard } from "./ExpedienteCitaCard";
import { ExpedienteDocumentosCard } from "./ExpedienteDocumentosCard";
import { ExpedienteHistorialCard } from "./ExpedienteHistorialCard";
import { ExpedienteProgresoEstados } from "./ExpedienteProgresoEstados";

function formatearFechaCorta(iso: string): string {
  try {
    return new Date(iso).toLocaleString("es-VE", { dateStyle: "medium", timeStyle: "short" });
  } catch {
    return iso;
  }
}

export function MiPanelView() {
  const s = useMiPanelState();
  const [seccion, setSeccion] = useState<SeccionCuenta>("tramites");

  useEffect(() => {
    if (typeof window === "undefined") return;
    const param = new URLSearchParams(window.location.search).get("seccion");
    if (param === "perfil" || param === "seguridad" || param === "tramites") {
      setSeccion(param);
    }
  }, []);

  if (!s.usuario && !s.cargando) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center bg-[#F8FAFC] px-4 text-center">
        <div className="max-w-md rounded-3xl border border-slate-200/80 bg-white p-8 shadow-xs">
          <h1 className="text-2xl font-bold text-[#0F294A]">Tu cuenta y expedientes</h1>
          <p className="mt-2 text-sm text-slate-600">
            Inicia sesión para consultar el seguimiento en tiempo real de tus trámites, administrar tu información personal y gestionar la seguridad de tu cuenta.
          </p>
          <div className="mt-6 flex flex-col gap-2.5 sm:flex-row sm:justify-center">
            <button
              type="button"
              onClick={() => s.setMostrarAuth(true)}
              className="rounded-full bg-[#2563EB] px-6 py-3 text-sm font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.28)] transition hover:bg-blue-700"
            >
              Iniciar sesión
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
            s.cargarSolicitudes();
          }}
        />
      </div>
    );
  }

  if (!s.usuario) {
    return (
      <div className="flex min-h-dvh items-center justify-center gap-2 bg-[#F8FAFC] text-sm text-slate-500">
        <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
        Cargando tu espacio personal...
      </div>
    );
  }

  const temaActual = TEMA_SECCION[seccion];

  return (
    <div
      className={`flex min-h-dvh flex-col transition-colors duration-500 ease-out lg:flex-row ${temaActual.fondoCanvas}`}
    >
      <CuentaSidebar
        usuario={s.usuario}
        seccionActiva={seccion}
        totalExpedientes={s.solicitudes.length}
        onCambiarSeccion={setSeccion}
      />

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 lg:px-12 lg:py-10">
        <div className="mx-auto max-w-5xl">
          {seccion === "tramites" && (
            <div className="animate-step-enter">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h1 className="text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl">
                    Mis trámites y seguimiento
                  </h1>
                  <p className="mt-1 text-sm text-slate-500">
                    Revisa en qué etapa va cada solicitud, carga documentos y agenda tu cita.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={s.cargarSolicitudes}
                    className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Actualizar
                  </button>
                  <Link
                    href="/"
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 lg:hidden"
                  >
                    <Plus className="h-4 w-4" />
                    Nuevo trámite
                  </Link>
                </div>
              </div>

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
                <div className="mt-6 rounded-3xl border border-dashed border-slate-200 bg-white py-16 text-center">
                  <p className="text-base font-bold text-[#0F294A]">
                    Aún no tienes trámites activos
                  </p>
                  <p className="mt-1 text-sm text-slate-500">
                    Explora el catálogo para iniciar tu primer trámite con SAIME, SAREN o SENIAT.
                  </p>
                  <Link
                    href="/"
                    className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#2563EB] px-5 py-2.5 text-xs font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.26)] transition hover:bg-blue-700"
                  >
                    Explorar catálogo de trámites
                  </Link>
                </div>
              ) : (
                <div className="mt-6 grid gap-6 xl:grid-cols-12">
                  <div className="space-y-3 xl:col-span-5">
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
                        <p className="mt-1.5 text-sm font-bold text-[#0F294A]">
                          {sol.tramite_titulo}
                        </p>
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
                    <div className="space-y-5 xl:col-span-7">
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
            </div>
          )}

          {seccion === "perfil" && (
            <CuentaInfoPersonalPanel
              usuario={s.usuario}
              onUsuarioActualizado={s.setUsuario}
            />
          )}

          {seccion === "seguridad" && (
            <CuentaSeguridadPanel
              usuario={s.usuario}
              onUsuarioActualizado={s.setUsuario}
            />
          )}
        </div>
      </main>
    </div>
  );
}
