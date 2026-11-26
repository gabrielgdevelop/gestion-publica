"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Clock,
  Download,
  FileCheck2,
  FileUp,
  History,
  Loader2,
  MapPin,
  Plus,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { SESION_EVENTO, obtenerUsuarioGuardado } from "@/core/api/apiClient";
import { CustomSelect } from "@/core/ui/CustomSelect";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { UbicacionPerfilForm } from "@/modules/auth/components/UbicacionPerfilForm";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import {
  obtenerDetalleTramite,
  obtenerSedesInstitucion,
} from "@/modules/motor-reglas/services/tramiteDetalle.service";
import type { SedeInstitucion } from "@/modules/motor-reglas/types/reglas.types";
import {
  agendarCitaTaquilla,
  descargarDocumentoSeguro,
  obtenerDetalleSolicitud,
  obtenerMisSolicitudes,
  subirDocumentoSolicitud,
} from "../services/expedientes.service";
import type { SolicitudTramite } from "../types/expediente.types";

const PASOS_ESTADO = [
  { codigo: "BORRADOR", etiqueta: "Borrador", orden: 1 },
  { codigo: "EN_REVISION_DOCS", etiqueta: "En revisión", orden: 2 },
  { codigo: "PREVALIDADA_QR", etiqueta: "Pre-validado QR", orden: 4 },
  { codigo: "CITA_AGENDADA", etiqueta: "Cita agendada", orden: 5 },
  { codigo: "EN_TAQUILLA", etiqueta: "En taquilla", orden: 6 },
  { codigo: "FINALIZADA", etiqueta: "Finalizado", orden: 9 },
];

const BLOQUES_HORARIOS = [
  "08:00 - 09:00",
  "09:00 - 10:00",
  "10:00 - 11:00",
  "11:00 - 12:00",
  "01:30 - 02:30",
  "02:30 - 03:30",
];

function formatearFecha(iso: string): string {
  try {
    return new Date(iso).toLocaleString("es-VE", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}

export function MiPanelView() {
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  const [solicitudes, setSolicitudes] = useState<SolicitudTramite[]>([]);
  const [seleccionadaId, setSeleccionadaId] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [subiendoDocId, setSubiendoDocId] = useState<string | null>(null);

  const [sedes, setSedes] = useState<SedeInstitucion[]>([]);
  const [sedeId, setSedeId] = useState("");
  const [fechaCita, setFechaCita] = useState("");
  const [bloqueHorario, setBloqueHorario] = useState(BLOQUES_HORARIOS[1]);
  const [agendando, setAgendando] = useState(false);
  const [editarUbicacion, setEditarUbicacion] = useState(false);

  const cargarSolicitudes = async () => {
    setCargando(true);
    setError(null);
    try {
      const lista = await obtenerMisSolicitudes();
      setSolicitudes(lista);
      const paramExp =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("expediente")
          : null;
      if (paramExp && lista.some((s) => s.id === paramExp)) {
        setSeleccionadaId(paramExp);
      } else if (lista.length > 0 && !seleccionadaId) {
        setSeleccionadaId(lista[0].id);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error cargando tus expedientes.");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    const sincronizar = () => {
      const u = obtenerUsuarioGuardado();
      setUsuario(u);
      if (u) {
        cargarSolicitudes();
      } else {
        setCargando(false);
      }
    };
    sincronizar();
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => window.removeEventListener(SESION_EVENTO, sincronizar);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const activa = solicitudes.find((s) => s.id === seleccionadaId) || solicitudes[0] || null;

  useEffect(() => {
    if (!activa) return;
    if (!["PREVALIDADA_QR", "CITA_AGENDADA"].includes(activa.estado_actual.codigo)) {
      setSedes([]);
      return;
    }
    obtenerDetalleTramite(activa.tramite_slug)
      .then((det) => obtenerSedesInstitucion(det.institucion.id))
      .then((lista) => {
        setSedes(lista);
        if (lista.length > 0) setSedeId(activa.cita_taquilla?.sede.id || lista[0].id);
      })
      .catch(() => setSedes([]));
  }, [activa?.id, activa?.estado_actual.codigo, activa?.tramite_slug, activa?.cita_taquilla?.sede.id]);

  const refrescarActiva = async (solicitudId: string) => {
    const actualizada = await obtenerDetalleSolicitud(solicitudId);
    setSolicitudes((prev) => prev.map((s) => (s.id === solicitudId ? actualizada : s)));
  };

  const handleSubirReemplazo = async (requisitoId: string, archivo: File | undefined) => {
    if (!activa || !archivo) return;
    setError(null);
    setSubiendoDocId(requisitoId);
    try {
      await subirDocumentoSolicitud(activa.id, requisitoId, archivo);
      await refrescarActiva(activa.id);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo subir el documento.");
    } finally {
      setSubiendoDocId(null);
    }
  };

  const handleAgendarCita = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activa || !sedeId || !fechaCita) return;
    setError(null);
    setAgendando(true);
    try {
      await agendarCitaTaquilla(activa.id, {
        sede_id: sedeId,
        fecha: fechaCita,
        bloque_horario: bloqueHorario,
      });
      await refrescarActiva(activa.id);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo agendar la cita.");
    } finally {
      setAgendando(false);
    }
  };

  if (!usuario && !cargando) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-20 text-center">
        <h1 className="text-2xl font-bold text-[#0F294A]">Panel de Expedientes</h1>
        <p className="mt-2 text-sm text-slate-600">
          Inicia sesión para consultar el tracking en tiempo real de tus trámites, subsanar observaciones y descargar tus comprobantes QR.
        </p>
        <button
          type="button"
          onClick={() => setMostrarAuth(true)}
          className="mt-6 rounded-xl bg-[#2563EB] px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700"
        >
          Iniciar sesión
        </button>
        <AuthGateModal
          abierto={mostrarAuth}
          onCerrar={() => setMostrarAuth(false)}
          onAutenticado={(u) => {
            setUsuario(u);
            setMostrarAuth(false);
            cargarSolicitudes();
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
            Mis Expedientes y Tracking
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Seguimiento paso a paso de tus solicitudes ciudadanas y empresariales.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={cargarSolicitudes}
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

      {/* Mi ubicación (opcional, administrable desde la cuenta en cualquier momento) */}
      {usuario && (
        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-[#0F294A]">
                <MapPin className="h-4 w-4" />
              </div>
              <div>
                <p className="text-sm font-bold text-[#0F294A]">Mi ubicación</p>
                {usuario.direccion ? (
                  <p className="text-xs text-slate-600">
                    {usuario.direccion.detalle}, {usuario.direccion.parroquia},{" "}
                    {usuario.direccion.municipio} ({usuario.direccion.estado})
                  </p>
                ) : (
                  <p className="text-xs text-slate-500">
                    Aún no has registrado tu ubicación. Puedes agregarla ahora o cuando un trámite la solicite.
                  </p>
                )}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setEditarUbicacion((v) => !v)}
              className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
            >
              {editarUbicacion
                ? "Cerrar"
                : usuario.direccion
                  ? "Actualizar ubicación"
                  : "Registrar ubicación"}
            </button>
          </div>

          {editarUbicacion && (
            <div className="mt-4">
              <UbicacionPerfilForm
                titulo={usuario.direccion ? "Actualizar tu ubicación" : "Registra tu ubicación"}
                onGuardado={(u) => {
                  setUsuario(u);
                  setEditarUbicacion(false);
                }}
              />
            </div>
          )}
        </section>
      )}

      {error && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {cargando ? (
        <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
          Cargando tus expedientes...
        </div>
      ) : solicitudes.length === 0 ? (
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
          {/* Lista lateral de expedientes */}
          <div className="space-y-3 lg:col-span-4">
            {solicitudes.map((sol) => {
              const seleccionado = activa?.id === sol.id;
              return (
                <button
                  key={sol.id}
                  type="button"
                  onClick={() => setSeleccionadaId(sol.id)}
                  className={`w-full rounded-2xl border p-4 text-left transition ${
                    seleccionado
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
                      {formatearFecha(sol.actualizado_en)}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Detalle completo del expediente */}
          {activa && (
            <div className="space-y-5 lg:col-span-8">
              {/* Progreso visual de estados */}
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-sm font-bold text-[#0F294A]">
                    Estado actual de tu trámite
                  </h2>
                  <EstadoBadge
                    codigo={activa.estado_actual.codigo}
                    nombre={activa.estado_actual.nombre}
                    colorUi={activa.estado_actual.color_ui}
                  />
                </div>

                {activa.estado_actual.codigo === "OBSERVADA" && (
                  <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                    Un funcionario observó uno de tus recaudos. Reemplaza el archivo marcado abajo para retomar la revisión sin perder tu expediente.
                  </p>
                )}

                <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-6">
                  {PASOS_ESTADO.map((st, idx) => {
                    const completado = activa.estado_actual.orden >= st.orden && activa.estado_actual.codigo !== "RECHAZADA";
                    return (
                      <div
                        key={st.codigo}
                        className={`rounded-xl border px-2.5 py-2 text-center transition ${
                          completado
                            ? "border-emerald-200 bg-emerald-50/70 text-emerald-800"
                            : "border-slate-200 bg-slate-50/60 text-slate-400"
                        }`}
                      >
                        <span className="block font-mono text-[10px] font-bold">
                          {completado ? "✓" : `0${idx + 1}`}
                        </span>
                        <span className="mt-0.5 block text-[11px] font-semibold leading-tight">
                          {st.etiqueta}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </section>

              <QrExpedienteCard
                codigoExpediente={activa.codigo_expediente}
                qrTokenHash={activa.qr_token_hash}
                tramiteTitulo={activa.tramite_titulo}
                institucionSiglas={activa.institucion}
              />

              {/* [FASE 2] Bloque de inmueble comentado temporalmente en modelo base SAIME/SAREN/SENIAT */}

              {/* Agendamiento de Cita en Sede */}
              {(activa.cita_taquilla ||
                ["PREVALIDADA_QR", "CITA_AGENDADA"].includes(activa.estado_actual.codigo)) && (
                <section className="rounded-2xl border border-blue-200 bg-white p-5 shadow-xs">
                  <div className="flex items-center gap-2">
                    <Calendar className="h-4 w-4 text-[#2563EB]" />
                    <h2 className="text-sm font-bold text-[#0F294A]">Cita presencial en taquilla</h2>
                  </div>

                  {activa.cita_taquilla && (
                    <div className="mt-3 rounded-xl bg-blue-50/70 p-3.5 text-xs text-[#0F294A]">
                      <p className="font-bold">{activa.cita_taquilla.sede.nombre}</p>
                      <p className="mt-0.5 text-slate-600">
                        Fecha: <strong>{activa.cita_taquilla.fecha}</strong> · Bloque:{" "}
                        <strong>{activa.cita_taquilla.bloque_horario}</strong> · Estatus:{" "}
                        <strong>{activa.cita_taquilla.estado_cita}</strong>
                      </p>
                    </div>
                  )}

                  {["PREVALIDADA_QR", "CITA_AGENDADA"].includes(activa.estado_actual.codigo) &&
                    sedes.length > 0 && (
                      <form onSubmit={handleAgendarCita} className="mt-4 grid gap-2.5 sm:grid-cols-4">
                        <CustomSelect
                          compact
                          searchable
                          className="sm:col-span-2"
                          ariaLabel="Seleccionar sede"
                          value={sedeId}
                          onChange={setSedeId}
                          placeholder="Selecciona una sede"
                          options={sedes.map((s) => ({
                            value: s.id,
                            label: s.nombre,
                            sublabel: `${s.direccion.municipio}, ${s.direccion.estado}`,
                          }))}
                        />
                        <input
                          type="date"
                          required
                          value={fechaCita}
                          onChange={(e) => setFechaCita(e.target.value)}
                          className="rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                        />
                        <CustomSelect
                          compact
                          ariaLabel="Bloque horario"
                          value={bloqueHorario}
                          onChange={setBloqueHorario}
                          placeholder="Horario"
                          options={BLOQUES_HORARIOS.map((b) => ({ value: b, label: b }))}
                        />
                        <button
                          type="submit"
                          disabled={agendando}
                          className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50 sm:col-span-4"
                        >
                          {agendando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                          {activa.cita_taquilla ? "Reprogramar cita en sede" : "Confirmar cita presencial"}
                        </button>
                      </form>
                    )}
                </section>
              )}

              {/* Documentos del expediente */}
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h2 className="text-sm font-bold text-[#0F294A]">Recaudos del expediente</h2>
                <div className="mt-3 space-y-2.5">
                  {activa.documentos.map((doc) => {
                    const requiereCarga = ["PENDIENTE", "RECHAZADO", "VENCIDO"].includes(
                      doc.estado.codigo
                    );
                    const exonerado = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
                    return (
                      <div
                        key={doc.id}
                        className={`rounded-xl border p-3.5 ${
                          doc.estado.codigo === "RECHAZADO"
                            ? "border-rose-200 bg-rose-50/40"
                            : exonerado
                              ? "border-emerald-200 bg-emerald-50/30"
                              : "border-slate-200 bg-slate-50/40"
                        }`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <p className="text-xs font-bold text-[#0F294A]">{doc.requisito_nombre}</p>
                            {doc.nombre_original && (
                              <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-500">
                                <FileCheck2 className="h-3.5 w-3.5 text-blue-600" />
                                {doc.nombre_original} · Código único: {doc.sha256_hash.slice(0, 10).toUpperCase()}
                              </p>
                            )}
                            {doc.observacion_revision && (
                              <p className="mt-1 text-[11px] font-medium text-slate-700">
                                {doc.observacion_revision}
                              </p>
                            )}
                          </div>
                          <EstadoBadge codigo={doc.estado.codigo} nombre={doc.estado.nombre} />
                        </div>

                        <div className="mt-3 flex flex-wrap items-center gap-2">
                          {doc.nombre_original && (
                            <button
                              type="button"
                              onClick={() =>
                                descargarDocumentoSeguro(doc.id, doc.nombre_original).catch(
                                  (err: unknown) =>
                                    setError(
                                      err instanceof Error
                                        ? err.message
                                        : "Error en descarga segura."
                                    )
                                )
                              }
                              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
                            >
                              <Download className="h-3.5 w-3.5 text-[#2563EB]" />
                              Descargar documento
                            </button>
                          )}

                          {requiereCarga && !activa.estado_actual.es_estado_final && (
                            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[#2563EB] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-blue-700">
                              {subiendoDocId === doc.requisito_id ? (
                                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                              ) : (
                                <FileUp className="h-3.5 w-3.5" />
                              )}
                              {doc.estado.codigo === "RECHAZADO"
                                ? "Subir reemplazo corregido"
                                : "Adjuntar documento"}
                              <input
                                type="file"
                                accept=".pdf,.jpg,.jpeg,.png"
                                className="hidden"
                                onChange={(e) =>
                                  handleSubirReemplazo(doc.requisito_id, e.target.files?.[0])
                                }
                              />
                            </label>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Verificaciones registradas */}
              {activa.verificaciones && activa.verificaciones.length > 0 && (
                <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-emerald-600" />
                    <h2 className="text-sm font-bold text-[#0F294A]">
                      Verificaciones realizadas ({activa.verificaciones.length})
                    </h2>
                  </div>
                  <div className="mt-3 space-y-2">
                    {activa.verificaciones.map((v) => (
                      <div
                        key={v.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 text-xs"
                      >
                        <div>
                          <p className="font-semibold text-[#0F294A]">{v.observacion}</p>
                          <p className="mt-0.5 text-[11px] text-slate-500">
                            {v.institucion_siglas || "Sistema"} · Código:{" "}
                            <span className="font-mono">{v.codigo_verificacion}</span>
                          </p>
                        </div>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                            v.resultado === "VALIDA"
                              ? "bg-emerald-50 text-emerald-700"
                              : v.resultado === "RECHAZADA"
                                ? "bg-rose-50 text-rose-700"
                                : "bg-amber-50 text-amber-800"
                          }`}
                        >
                          {v.resultado}
                        </span>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {/* Línea de tiempo inmutable */}
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex items-center gap-2">
                  <History className="h-4 w-4 text-[#2563EB]" />
                  <h2 className="text-sm font-bold text-[#0F294A]">
                    Línea de tiempo auditable ({activa.historial_estados.length} eventos)
                  </h2>
                </div>

                <ol className="mt-4 space-y-4 border-l-2 border-slate-200 pl-4">
                  {activa.historial_estados.map((item) => (
                    <li key={item.id} className="relative">
                      <span className="absolute -left-[23px] top-1 flex h-3 w-3 items-center justify-center rounded-full bg-[#2563EB] ring-4 ring-white" />
                      <div className="flex flex-wrap items-center gap-2">
                        <EstadoBadge
                          codigo={item.estado_nuevo.codigo}
                          nombre={item.estado_nuevo.nombre}
                          colorUi={item.estado_nuevo.color_ui}
                        />
                        {item.institucion_siglas && (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-600">
                            {item.institucion_siglas}
                          </span>
                        )}
                        <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                          <Clock className="h-3 w-3" />
                          {formatearFecha(item.creado_en)}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-700">{item.observacion}</p>
                      <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-400">
                        <CheckCircle2 className="h-3 w-3" />
                        Ejecutado por: {item.actor_nombre}
                      </p>
                    </li>
                  ))}
                </ol>
              </section>
            </div>
          )}
        </div>
      )}
    </main>
  );
}
