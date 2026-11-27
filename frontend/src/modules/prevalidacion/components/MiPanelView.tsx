"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Calendar,
  CheckCircle2,
  Clock,
  CreditCard,
  Eye,
  FileText,
  History,
  Loader2,
  Plus,
  QrCode,
  RefreshCw,
} from "lucide-react";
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

type SubseccionTramite = "documentos" | "qr" | "pago" | "cita" | "historial";
type FiltroBandejaCiudadano = "todos" | "sin_procesar" | "en_curso" | "finalizados";

const ESTADOS_SIN_PROCESAR = new Set(["BORRADOR", "PENDIENTE_PAGO"]);

const API_PUBLIC_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080/api/v1";

const COLOR_BORDE_ESTADO: Record<string, string> = {
  slate: "border-l-slate-400",
  amber: "border-l-amber-500",
  rose: "border-l-rose-500",
  emerald: "border-l-emerald-600",
  blue: "border-l-blue-500",
  indigo: "border-l-indigo-500",
  teal: "border-l-teal-500",
  red: "border-l-red-500",
  green: "border-l-green-600",
  sky: "border-l-sky-500",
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
  const searchParams = useSearchParams();
  const seccionParam = searchParams.get("seccion");
  const expedienteParam = searchParams.get("expediente");
  const [seccion, setSeccion] = useState<SeccionCuenta>("tramites");
  const [filtroBandeja, setFiltroBandeja] = useState<FiltroBandejaCiudadano>("todos");
  const [subseccionTramite, setSubseccionTramite] =
    useState<SubseccionTramite>("documentos");
  const [visorCapturaPago, setVisorCapturaPago] = useState<{
    url: string;
    nombre: string;
  } | null>(null);

  useEffect(() => {
    if (
      seccionParam === "perfil" ||
      seccionParam === "seguridad" ||
      seccionParam === "tramites" ||
      seccionParam === "boveda"
    ) {
      setSeccion(seccionParam);
    } else {
      setSeccion("tramites");
    }
    if (seccionParam === "tramites" && !expedienteParam) {
      s.setSeleccionadaId(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seccionParam, expedienteParam]);

  const totalSinProcesar = useMemo(
    () =>
      s.solicitudes.filter((sol) => ESTADOS_SIN_PROCESAR.has(sol.estado_actual.codigo)).length,
    [s.solicitudes]
  );
  const totalEnCurso = useMemo(
    () =>
      s.solicitudes.filter(
        (sol) =>
          !sol.estado_actual.es_estado_final &&
          !ESTADOS_SIN_PROCESAR.has(sol.estado_actual.codigo)
      ).length,
    [s.solicitudes]
  );
  const totalFinalizados = useMemo(
    () => s.solicitudes.filter((sol) => sol.estado_actual.es_estado_final).length,
    [s.solicitudes]
  );

  const solicitudesVisibles = useMemo(() => {
    if (filtroBandeja === "todos") return s.solicitudes;
    if (filtroBandeja === "sin_procesar") {
      return s.solicitudes.filter((sol) => ESTADOS_SIN_PROCESAR.has(sol.estado_actual.codigo));
    }
    if (filtroBandeja === "finalizados") {
      return s.solicitudes.filter((sol) => sol.estado_actual.es_estado_final);
    }
    return s.solicitudes.filter(
      (sol) =>
        !sol.estado_actual.es_estado_final &&
        !ESTADOS_SIN_PROCESAR.has(sol.estado_actual.codigo)
    );
  }, [s.solicitudes, filtroBandeja]);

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
        onCambiarSeccion={(nueva) => {
          setSeccion(nueva);
          if (nueva === "tramites") {
            s.setSeleccionadaId(null);
          }
        }}
      />

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 lg:px-12 lg:py-10">
        <div className="mx-auto max-w-5xl">
          {seccion === "tramites" && (
            <div className="animate-step-enter">
              {s.error && (
                <div className="mb-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {s.error}
                </div>
              )}

              {s.activa ? (
                /* VISTA 2: Espacio amplio del expediente seleccionado (patrón Backoffice) */
                <div className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <button
                      type="button"
                      onClick={() => s.setSeleccionadaId(null)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
                    >
                      <ArrowLeft className="h-3.5 w-3.5" />
                      Volver a mis trámites
                    </button>

                    <button
                      type="button"
                      onClick={s.cargarSolicitudes}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Actualizar
                    </button>
                  </div>

                  {/* Cabecera del expediente + progreso */}
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs font-bold text-[#2563EB]">
                            {s.activa.codigo_expediente}
                          </span>
                          <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                            {s.activa.institucion}
                          </span>
                        </div>
                        <h1 className="mt-1.5 text-xl font-bold text-[#0F294A]">
                          {s.activa.tramite_titulo}
                        </h1>
                        <p className="mt-0.5 text-xs text-slate-500">
                          Actualizado el {formatearFechaCorta(s.activa.actualizado_en)}
                        </p>
                      </div>
                      <EstadoBadge
                        codigo={s.activa.estado_actual.codigo}
                        nombre={s.activa.estado_actual.nombre}
                        colorUi={s.activa.estado_actual.color_ui}
                      />
                    </div>

                    <div className="mt-5">
                      <ExpedienteProgresoEstados solicitud={s.activa} />
                    </div>

                    {s.activa.instruccion_institucional && (
                      <div
                        className={`mt-4 rounded-2xl border p-4 text-xs leading-relaxed ${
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

                    {/* Pestañas separadas y responsivas (sin scroll horizontal roto en móvil) */}
                    <nav
                      aria-label="Secciones del expediente"
                      className="mt-5 grid grid-cols-2 gap-2 border-t border-slate-100 pt-4 sm:flex sm:flex-wrap"
                    >
                      {(
                        [
                          { id: "documentos", etiqueta: "Documentos", icono: FileText },
                          { id: "qr", etiqueta: "Comprobante QR", icono: QrCode },
                          ...(Number(s.activa.tramite_monto_usd || 0) > 0
                            ? [{ id: "pago", etiqueta: "Pago Móvil", icono: CreditCard }]
                            : []),
                          { id: "cita", etiqueta: "Cita", icono: Calendar },
                          {
                            id: "historial",
                            etiqueta: `Historial (${s.activa.historial_estados.length})`,
                            icono: History,
                          },
                        ] as { id: SubseccionTramite; etiqueta: string; icono: typeof FileText }[]
                      ).map(({ id, etiqueta, icono: Icono }) => (
                        <button
                          key={id}
                          type="button"
                          aria-pressed={subseccionTramite === id}
                          onClick={() => setSubseccionTramite(id)}
                          className={`inline-flex items-center justify-center gap-1.5 rounded-xl px-3.5 py-2.5 text-xs font-semibold transition sm:justify-start sm:rounded-full sm:px-4 sm:py-2 ${
                            subseccionTramite === id
                              ? "bg-[#0F294A] text-white shadow-2xs"
                              : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-[#0F294A]"
                          }`}
                        >
                          <Icono className="h-3.5 w-3.5 shrink-0" />
                          <span className="truncate">{etiqueta}</span>
                        </button>
                      ))}
                    </nav>
                  </div>

                  {/* Contenido amplio por pestaña */}
                  {subseccionTramite === "documentos" && (
                    <ExpedienteDocumentosCard
                      solicitud={s.activa}
                      subiendoDocId={s.subiendoDocId}
                      onSubirReemplazo={s.handleSubirReemplazo}
                      onError={s.setError}
                    />
                  )}

                  {subseccionTramite === "qr" && (
                    <div className="mx-auto max-w-md">
                      <QrExpedienteCard
                        codigoExpediente={s.activa.codigo_expediente}
                        qrTokenHash={s.activa.qr_token_hash}
                        tramiteTitulo={s.activa.tramite_titulo}
                        institucionSiglas={s.activa.institucion}
                      />
                    </div>
                  )}

                  {subseccionTramite === "pago" &&
                    Number(s.activa.tramite_monto_usd || 0) > 0 &&
                    (s.activa.pago_movil?.estado_orden === "CONCILIADA" ||
                    s.activa.pago_movil?.estado_orden === "REPORTADA" ? (
                      <section
                        className={`rounded-2xl border p-5 text-xs ${
                          s.activa.pago_movil.estado_orden === "CONCILIADA"
                            ? "border-emerald-200 bg-emerald-50/70 text-emerald-950"
                            : "border-blue-200 bg-blue-50/70 text-[#0F294A]"
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2.5">
                            <CheckCircle2
                              className={`h-5 w-5 shrink-0 ${
                                s.activa.pago_movil.estado_orden === "CONCILIADA"
                                  ? "text-emerald-600"
                                  : "text-[#2563EB]"
                              }`}
                            />
                            <div>
                              <h3 className="text-sm font-bold">
                                {s.activa.pago_movil.estado_orden === "CONCILIADA"
                                  ? "Pago Móvil verificado por la institución"
                                  : "Pago Móvil reportado · Pendiente de verificación por funcionario"}
                              </h3>
                              <p className="text-[11px] opacity-80">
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
                                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-[#0F294A] hover:bg-slate-50"
                              >
                                <Eye className="h-3.5 w-3.5" />
                                Ver captura enviada
                              </button>
                            )}
                        </div>
                        <dl className="mt-4 grid gap-3 rounded-xl bg-white/90 p-4 sm:grid-cols-2">
                          <div>
                            <dt className="text-slate-500">Referencia bancaria</dt>
                            <dd className="font-mono font-bold text-[#0F294A]">
                              {s.activa.pago_movil.numero_referencia || "—"}
                            </dd>
                          </div>
                          <div>
                            <dt className="text-slate-500">Monto reportado</dt>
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
                        motivoRechazoPrevio={s.activa.pago_movil?.motivo_rechazo || ""}
                        onConciliado={() => {
                          s.cargarSolicitudes();
                        }}
                      />
                    ))}

                  {subseccionTramite === "cita" &&
                    (s.activa.cita_taquilla ||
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
                      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                        <h3 className="text-sm font-bold text-[#0F294A]">
                          Tu cita presencial
                        </h3>
                        <p className="mt-1 text-xs leading-relaxed text-slate-600">
                          Podrás agendarla cuando tus recaudos hayan sido revisados y el trámite esté listo para pasar a taquilla.
                        </p>
                      </section>
                    ))}

                  {subseccionTramite === "historial" && (
                    <ExpedienteHistorialCard solicitud={s.activa} />
                  )}
                </div>
              ) : (
                /* VISTA 1: Bandeja organizada de Mis Trámites (estilo Backoffice con botón "Gestionar") */
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200/80 pb-4">
                    <div>
                      <h1 className="text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl">
                        Mis trámites y seguimiento
                      </h1>
                      <p className="mt-1 text-sm text-slate-500">
                        Selecciona una solicitud para revisar tus recaudos, comprobante QR, pagos y cita.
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
                    <>
                      <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                        <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:items-center">
                          {(
                            [
                              ["todos", `Todos (${s.solicitudes.length})`],
                              ["sin_procesar", `Sin procesar (${totalSinProcesar})`],
                              ["en_curso", `En curso (${totalEnCurso})`],
                              ["finalizados", `Finalizados (${totalFinalizados})`],
                            ] as const
                          ).map(([id, etiqueta]) => (
                            <button
                              key={id}
                              type="button"
                              onClick={() => setFiltroBandeja(id)}
                              className={`rounded-xl px-4 py-2.5 text-center text-sm font-semibold transition sm:rounded-full ${
                                filtroBandeja === id
                                  ? "bg-[#0F294A] text-white shadow-xs"
                                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                              }`}
                            >
                              {etiqueta}
                            </button>
                          ))}
                        </div>
                        <span className="hidden text-xs text-slate-500 lg:inline">
                          Abre cualquier solicitud para gestionar sus documentos y QR.
                        </span>
                      </div>

                      {solicitudesVisibles.length === 0 ? (
                        <div className="mt-4 rounded-2xl border border-dashed border-slate-300 bg-white py-14 text-center">
                          <p className="text-sm font-bold text-[#0F294A]">
                            No tienes trámites en esta categoría
                          </p>
                          <p className="mt-1 text-xs text-slate-500">
                            Cambia el filtro superior para ver tus demás expedientes.
                          </p>
                        </div>
                      ) : (
                        <div className="mt-4 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
                          <div className="divide-y divide-slate-100">
                            {solicitudesVisibles.map((sol) => {
                              const borde =
                                COLOR_BORDE_ESTADO[sol.estado_actual.color_ui] ||
                                COLOR_BORDE_ESTADO.slate;
                              const docsListos = sol.documentos.filter((d) =>
                                [
                                  "EXONERADO_INTEROPERABILIDAD",
                                  "CARGADO",
                                  "APROBADO",
                                  "EN_REVISION",
                                ].includes(d.estado.codigo)
                              ).length;

                              return (
                                <div
                                  key={sol.id}
                                  role="button"
                                  tabIndex={0}
                                  onClick={() => {
                                    s.setSeleccionadaId(sol.id);
                                    setSubseccionTramite("documentos");
                                  }}
                                  onKeyDown={(e) => {
                                    if (e.key === "Enter" || e.key === " ") {
                                      e.preventDefault();
                                      s.setSeleccionadaId(sol.id);
                                      setSubseccionTramite("documentos");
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
                                      {Number(sol.tramite_monto_usd || 0) > 0 && (
                                        <span
                                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                            sol.pago_movil?.estado_orden === "CONCILIADA"
                                              ? "bg-emerald-50 text-emerald-700"
                                              : sol.pago_movil?.estado_orden === "REPORTADA"
                                                ? "bg-blue-50 text-[#1D4ED8]"
                                                : "bg-amber-50 text-amber-800"
                                          }`}
                                        >
                                          {sol.pago_movil?.estado_orden === "CONCILIADA"
                                            ? "Pago verificado"
                                            : sol.pago_movil?.estado_orden === "REPORTADA"
                                              ? "Pago por verificar"
                                              : `Pago pendiente ($${sol.tramite_monto_usd})`}
                                        </span>
                                      )}
                                    </div>
                                    <p className="mt-1.5 text-sm font-bold text-[#0F294A] group-hover:text-[#2563EB]">
                                      {sol.tramite_titulo}
                                    </p>
                                    <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                                      <span>
                                        Recaudos:{" "}
                                        <strong className="text-slate-700">
                                          {docsListos}/{sol.documentos.length}
                                        </strong>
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
                                        : "Gestionar"}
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
