"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, CheckCircle2, CreditCard, Eye, Loader2, Plus, RefreshCw } from "lucide-react";
import { DocumentoVisorModal } from "@/core/ui/DocumentoVisorModal";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { useMiPanelState } from "../hooks/useMiPanelState";
import { CuentaBovedaPanel } from "./CuentaBovedaPanel";
import { CuentaInfoPersonalPanel } from "./CuentaInfoPersonalPanel";
import { CuentaSeguridadPanel } from "./CuentaSeguridadPanel";
import { CuentaSidebar, TEMA_SECCION, type SeccionCuenta } from "./CuentaSidebar";
import { ExpedienteCitaCard } from "./ExpedienteCitaCard";
import { ExpedienteDocumentosCard } from "./ExpedienteDocumentosCard";
import { ExpedienteHistorialCard } from "./ExpedienteHistorialCard";
import { ExpedienteProgresoEstados } from "./ExpedienteProgresoEstados";
import { PagoMovilCasheaCard } from "./PagoMovilCasheaCard";

type SubseccionTramite = "resumen" | "pago" | "cita" | "historial";

const API_PUBLIC_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1";

const TONOS_TARJETA_ESTADO: Record<string, string> = {
  slate: "border-l-slate-400 bg-slate-50",
  amber: "border-l-amber-400 bg-amber-50/70",
  rose: "border-l-rose-400 bg-rose-50/70",
  emerald: "border-l-emerald-500 bg-emerald-50/70",
  blue: "border-l-blue-500 bg-blue-50/70",
  indigo: "border-l-indigo-500 bg-indigo-50/70",
  teal: "border-l-teal-500 bg-teal-50/70",
  red: "border-l-red-500 bg-red-50/70",
  green: "border-l-green-500 bg-green-50/70",
};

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
  const [subseccionTramite, setSubseccionTramite] =
    useState<SubseccionTramite>("resumen");
  const [visorCapturaPago, setVisorCapturaPago] = useState<{
    url: string;
    nombre: string;
  } | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const param = new URLSearchParams(window.location.search).get("seccion");
    if (
      param === "perfil" ||
      param === "seguridad" ||
      param === "tramites" ||
      param === "boveda"
    ) {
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
                    <div className="px-1 pb-1">
                      <h2 className="text-sm font-bold text-[#0F294A]">Elige un trámite</h2>
                      <p className="mt-1 text-xs text-slate-500">
                        Selecciona una solicitud para revisar sus recaudos, cita e historial.
                      </p>
                    </div>
                    {s.solicitudes.map((sol) => (
                      <button
                        key={sol.id}
                        type="button"
                        aria-pressed={s.activa?.id === sol.id}
                        onClick={() => {
                          s.setSeleccionadaId(sol.id);
                          setSubseccionTramite("resumen");
                        }}
                        className={`w-full rounded-2xl border border-l-4 p-4 text-left transition ${
                          s.activa?.id === sol.id
                            ? `${TONOS_TARJETA_ESTADO[sol.estado_actual.color_ui] || TONOS_TARJETA_ESTADO.slate} border-slate-200 shadow-sm ring-2 ring-blue-500/15`
                            : `${TONOS_TARJETA_ESTADO[sol.estado_actual.color_ui] || TONOS_TARJETA_ESTADO.slate} border-slate-200 hover:border-slate-300`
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
                      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
                        <div className="border-b border-slate-100 px-4 py-4 sm:px-5">
                          <p className="font-mono text-[11px] font-bold text-slate-400">
                            {s.activa.codigo_expediente}
                          </p>
                          <h2 className="mt-1 text-base font-bold text-[#0F294A]">
                            {s.activa.tramite_titulo}
                          </h2>
                          <nav
                            aria-label="Secciones del trámite"
                            className="mt-4 flex gap-1 overflow-x-auto"
                          >
                            {(
                              [
                                ["resumen", "Resumen"],
                                ...(Number(s.activa.tramite_monto_usd || 0) > 0
                                  ? ([["pago", "Pago Móvil"]] as const)
                                  : []),
                                ["cita", "Cita"],
                                ["historial", "Historial"],
                              ] as const
                            ).map(([id, etiqueta]) => (
                              <button
                                key={id}
                                type="button"
                                aria-pressed={subseccionTramite === id}
                                onClick={() => setSubseccionTramite(id)}
                                className={`shrink-0 rounded-full px-3.5 py-2 text-xs font-semibold transition ${
                                  subseccionTramite === id
                                    ? "bg-[#0F294A] text-white"
                                    : "text-slate-500 hover:bg-slate-100 hover:text-[#0F294A]"
                                }`}
                              >
                                {etiqueta}
                              </button>
                            ))}
                          </nav>
                        </div>

                        <div className="space-y-4 p-4 sm:p-5">
                          {subseccionTramite === "resumen" && (
                            <>
                              <ExpedienteProgresoEstados solicitud={s.activa} />
                              {s.activa.instruccion_institucional && (
                                <div
                                  className={`rounded-2xl border p-4 text-xs leading-relaxed ${
                                    ["APROBADO", "APROBADA", "FINALIZADA", "FINALIZADO"].includes(
                                      s.activa.estado_actual.codigo
                                    )
                                      ? "border-emerald-200 bg-emerald-50/80 text-emerald-950"
                                      : ["OBSERVADA", "RECHAZADA", "RECHAZADO"].includes(
                                            s.activa.estado_actual.codigo
                                          )
                                        ? "border-rose-200 bg-rose-50/80 text-rose-950"
                                        : "border-blue-200 bg-blue-50/70 text-[#0F294A]"
                                  }`}
                                >
                                  <p className="font-bold">
                                    Instrucciones de {s.activa.institucion}:
                                  </p>
                                  <p className="mt-1">{s.activa.instruccion_institucional}</p>
                                </div>
                              )}
                              <div className="grid items-stretch gap-4 lg:grid-cols-2">
                                <QrExpedienteCard
                                  codigoExpediente={s.activa.codigo_expediente}
                                  qrTokenHash={s.activa.qr_token_hash}
                                  tramiteTitulo={s.activa.tramite_titulo}
                                  institucionSiglas={s.activa.institucion}
                                />
                                <ExpedienteDocumentosCard
                                  solicitud={s.activa}
                                  subiendoDocId={s.subiendoDocId}
                                  onSubirReemplazo={s.handleSubirReemplazo}
                                  onError={s.setError}
                                />
                              </div>
                            </>
                          )}

                          {subseccionTramite === "pago" &&
                            Number(s.activa.tramite_monto_usd || 0) > 0 &&
                            (s.activa.pago_movil?.estado_orden === "CONCILIADA" ? (
                              <section className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-5 text-xs text-emerald-950">
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <div className="flex items-center gap-2">
                                    <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                                    <div>
                                      <h3 className="text-sm font-bold text-emerald-900">
                                        Pago Móvil reportado y registrado
                                      </h3>
                                      <p className="text-[11px] text-emerald-800">
                                        Orden {s.activa.pago_movil.codigo_orden}
                                      </p>
                                    </div>
                                  </div>
                                  {s.activa.pago_movil.tiene_captura &&
                                    s.activa.pago_movil.reporte_id && (
                                      <button
                                        type="button"
                                        onClick={() =>
                                          setVisorCapturaPago({
                                            url: `${API_PUBLIC_URL}/pagos/reportes/${s.activa?.pago_movil?.reporte_id}/captura/`,
                                            nombre:
                                              s.activa?.pago_movil?.captura_nombre ||
                                              "comprobante-pago-movil.png",
                                          })
                                        }
                                        className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-white px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-50"
                                      >
                                        <Eye className="h-3.5 w-3.5" />
                                        Ver captura enviada
                                      </button>
                                    )}
                                </div>
                                <dl className="mt-4 grid gap-2 rounded-xl bg-white/80 p-3.5 sm:grid-cols-2">
                                  <div>
                                    <dt className="text-slate-500">Referencia bancaria</dt>
                                    <dd className="font-mono font-bold text-[#0F294A]">
                                      {s.activa.pago_movil.numero_referencia || "—"}
                                    </dd>
                                  </div>
                                  <div>
                                    <dt className="text-slate-500">Monto pagado</dt>
                                    <dd className="font-mono font-bold text-[#0F294A]">
                                      Bs. {s.activa.pago_movil.monto_bs} (${s.activa.pago_movil.monto_usd} USD)
                                    </dd>
                                  </div>
                                </dl>
                              </section>
                            ) : (
                              <PagoMovilCasheaCard
                                solicitudId={String(s.activa.id)}
                                montoUsd={Number(s.activa.tramite_monto_usd)}
                                cedulaDefault={
                                  s.usuario
                                    ? `${s.usuario.tipo_documento.codigo}-${s.usuario.numero_documento}`
                                    : ""
                                }
                                telefonoDefault={s.usuario?.telefono || ""}
                                onConciliado={() => {
                                  s.cargarSolicitudes();
                                }}
                              />
                            ))}

                          {subseccionTramite === "cita" && (
                            s.activa.cita_taquilla ||
                            ["PREVALIDADA_QR", "CITA_AGENDADA"].includes(
                              s.activa.estado_actual.codigo
                            ) ? (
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
                            ) : (
                              <section className="rounded-2xl border border-slate-200 bg-slate-50/70 p-5">
                                <h3 className="text-sm font-bold text-[#0F294A]">
                                  Tu cita presencial
                                </h3>
                                <p className="mt-1 text-xs leading-relaxed text-slate-600">
                                  Podrás agendarla cuando tus recaudos hayan sido revisados y el
                                  trámite esté listo para pasar a taquilla.
                                </p>
                              </section>
                            )
                          )}

                          {subseccionTramite === "historial" && (
                            <ExpedienteHistorialCard solicitud={s.activa} />
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {seccion === "boveda" && <CuentaBovedaPanel />}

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

      <DocumentoVisorModal
        documentoId={null}
        urlPersonalizada={visorCapturaPago?.url ?? null}
        titulo="Captura de Pago Móvil (BNC)"
        nombreArchivo={visorCapturaPago?.nombre ?? "comprobante.png"}
        onCerrar={() => setVisorCapturaPago(null)}
      />
    </div>
  );
}
