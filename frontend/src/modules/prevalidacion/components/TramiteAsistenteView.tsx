"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  FileCheck2,
  FileUp,
  Loader2,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { SESION_EVENTO, obtenerUsuarioGuardado } from "@/core/api/apiClient";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { QrExpedienteCard } from "@/core/ui/QrExpedienteCard";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import { UbicacionPerfilForm } from "@/modules/auth/components/UbicacionPerfilForm";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import { ejecutarCruceOnceOnly } from "@/modules/interoperabilidad/services/interoperabilidad.service";
import type { ResumenCruceOnceOnly } from "@/modules/interoperabilidad/types/interoperabilidad.types";
import {
  evaluarCasoTramite,
  obtenerDetalleTramite,
} from "@/modules/motor-reglas/services/tramiteDetalle.service";
import type {
  EvaluacionCasoResponse,
  TramiteDetalle,
} from "@/modules/motor-reglas/types/reglas.types";
import {
  crearSolicitudTramite,
  obtenerDetalleSolicitud,
  subirDocumentoSolicitud,
} from "../services/expedientes.service";
import type { SolicitudTramite } from "../types/expediente.types";
// import { InmuebleSelector } from "./InmuebleSelector"; // [FASE 2] Comentado temporalmente en modelo base SAIME/SAREN/SENIAT

interface TramiteAsistenteViewProps {
  slug: string;
}

export function TramiteAsistenteView({ slug }: TramiteAsistenteViewProps) {
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  const [tramite, setTramite] = useState<TramiteDetalle | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [paso, setPaso] = useState<1 | 2 | 3>(1);
  const [respuestas, setRespuestas] = useState<Record<string, string>>({});
  const [evaluacion, setEvaluacion] = useState<EvaluacionCasoResponse | null>(null);
  const [evaluando, setEvaluando] = useState(false);

  const [solicitud, setSolicitud] = useState<SolicitudTramite | null>(null);
  const [cruce, setCruce] = useState<ResumenCruceOnceOnly | null>(null);
  const [procesandoPaso, setProcesandoPaso] = useState(false);
  const [subiendoDocId, setSubiendoDocId] = useState<string | null>(null);
  const [pedirUbicacion, setPedirUbicacion] = useState(false);

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioGuardado());
    sincronizar();
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => window.removeEventListener(SESION_EVENTO, sincronizar);
  }, []);

  useEffect(() => {
    setCargando(true);
    setError(null);
    obtenerDetalleTramite(slug)
      .then((data) => {
        setTramite(data);
        const iniciales: Record<string, string> = {};
        data.reglas.forEach((r) => {
          if (r.opciones.length > 0) {
            iniciales[r.clave] = r.opciones[0].valor;
          }
        });
        setRespuestas(iniciales);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "No se encontró el trámite solicitado.");
      })
      .finally(() => setCargando(false));
  }, [slug]);

  useEffect(() => {
    if (!tramite) return;
    setEvaluando(true);
    evaluarCasoTramite(tramite.slug, respuestas)
      .then(setEvaluacion)
      .catch(() => {})
      .finally(() => setEvaluando(false));
  }, [tramite, respuestas]);

  const handleIniciarExpedienteYCruce = async () => {
    if (!tramite) return;
    if (!usuario) {
      setMostrarAuth(true);
      return;
    }

    if (tramite.requiere_cita && !usuario.direccion) {
      setPedirUbicacion(true);
      setError("Registra tu ubicación para continuar con este trámite y asignarte una sede cercana.");
      return;
    }

    setError(null);
    setProcesandoPaso(true);
    try {
      const nuevaSolicitud = await crearSolicitudTramite(tramite.slug, {
        respuestas_reglas: respuestas,
      });
      setSolicitud(nuevaSolicitud);
      setPaso(2);

      const resultadoCruce = await ejecutarCruceOnceOnly(nuevaSolicitud.id);
      setCruce(resultadoCruce);

      const solicitudActualizada = await obtenerDetalleSolicitud(nuevaSolicitud.id);
      setSolicitud(solicitudActualizada);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error al iniciar el expediente.");
    } finally {
      setProcesandoPaso(false);
    }
  };

  const handleSubirArchivo = async (requisitoId: string, archivo: File | undefined) => {
    if (!solicitud || !archivo) return;
    setError(null);
    setSubiendoDocId(requisitoId);
    try {
      await subirDocumentoSolicitud(solicitud.id, requisitoId, archivo);
      const actualizada = await obtenerDetalleSolicitud(solicitud.id);
      setSolicitud(actualizada);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error al validar el archivo.");
    } finally {
      setSubiendoDocId(null);
    }
  };

  if (cargando) {
    return (
      <div className="mx-auto flex max-w-4xl items-center justify-center gap-2 py-24 text-sm text-slate-500">
        <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
        Cargando ficha técnica y motor de reglas...
      </div>
    );
  }

  if (!tramite) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-20 text-center">
        <p className="text-base font-bold text-[#0F294A]">Trámite no disponible</p>
        <p className="mt-1 text-sm text-slate-500">{error}</p>
        <Link
          href="/"
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2.5 text-sm font-semibold text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Volver al catálogo
        </Link>
      </div>
    );
  }

  const pasosMeta = [
    { num: 1, titulo: "Tu caso y requisitos" },
    { num: 2, titulo: "Validación con el ente" },
    { num: 3, titulo: "Documentos y QR" },
  ];

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 transition hover:text-[#0F294A]"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Volver al catálogo
      </Link>

      {/* Cabecera de ficha técnica */}
      <section className="mt-4 rounded-3xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1 text-xs font-bold text-[#0F294A]">
              <Building2 className="h-3.5 w-3.5 text-[#2563EB]" />
              {tramite.institucion.siglas}
            </span>
            {tramite.institucion.tipo_entidad && (
              <span className="rounded-lg bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700">
                {tramite.institucion.tipo_entidad.nombre}
              </span>
            )}
            <span className="font-mono text-xs text-slate-400">{tramite.version}</span>
          </div>

          {solicitud && (
            <EstadoBadge
              codigo={solicitud.estado_actual.codigo}
              nombre={solicitud.estado_actual.nombre}
              colorUi={solicitud.estado_actual.color_ui}
            />
          )}
        </div>

        <h1 className="mt-4 text-2xl font-bold tracking-tight text-[#0F294A] sm:text-3xl">
          {tramite.titulo}
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">
          {tramite.descripcion_corta}
        </p>

        <div className="mt-6 grid gap-3 border-t border-slate-100 pt-5 sm:grid-cols-4">
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Tiempo estimado</span>
            <span className="mt-0.5 flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
              <Clock className="h-3.5 w-3.5 text-[#2563EB]" />
              {tramite.tiempo_estimado}
            </span>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Costo base</span>
            <span className="mt-0.5 flex items-center gap-1.5 text-xs font-bold text-[#0F294A]">
              <Wallet className="h-3.5 w-3.5 text-emerald-600" />
              {tramite.costo_base}
            </span>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Vigencia</span>
            <span className="mt-0.5 block text-xs font-bold text-[#0F294A]">{tramite.vigencia}</span>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <span className="block text-[11px] font-medium text-slate-400">Canal</span>
            <span className="mt-0.5 block text-xs font-bold text-[#0F294A]">{tramite.canal}</span>
          </div>
        </div>
      </section>

      {/* Stepper de 3 pasos */}
      <div className="mt-6 grid grid-cols-3 gap-2 sm:gap-4">
        {pasosMeta.map((p) => {
          const activo = paso === p.num;
          const completado = paso > p.num;
          return (
            <div
              key={p.num}
              className={`flex items-center gap-2.5 rounded-2xl border px-3.5 py-3 transition ${
                activo
                  ? "border-[#2563EB] bg-blue-50/70 text-[#0F294A]"
                  : completado
                    ? "border-emerald-200 bg-emerald-50/60 text-emerald-800"
                    : "border-slate-200 bg-white text-slate-400"
              }`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  activo
                    ? "bg-[#2563EB] text-white"
                    : completado
                      ? "bg-emerald-600 text-white"
                      : "bg-slate-100 text-slate-500"
                }`}
              >
                {completado ? "✓" : p.num}
              </span>
              <span className="text-xs font-semibold leading-tight">{p.titulo}</span>
            </div>
          );
        })}
      </div>

      {error && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* PASO 1: Reglas condicionales, aranceles e inmueble */}
      {paso === 1 && (
        <div className="animate-step-enter mt-6 grid gap-6 lg:grid-cols-5">
          <div className="space-y-5 lg:col-span-3">
            {tramite.reglas.length > 0 ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                <h2 className="text-base font-bold text-[#0F294A]">
                  Define tu caso exacto
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Tus respuestas filtran automáticamente los recaudos obligatorios y aranceles aplicables.
                </p>

                <div className="mt-5 space-y-5">
                  {tramite.reglas.map((regla) => (
                    <div key={regla.id}>
                      <p className="text-sm font-semibold text-[#0F294A]">{regla.pregunta}</p>
                      <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                        {regla.opciones.map((op) => {
                          const marcada = respuestas[regla.clave] === op.valor;
                          return (
                            <button
                              key={op.id}
                              type="button"
                              onClick={() =>
                                setRespuestas((prev) => ({ ...prev, [regla.clave]: op.valor }))
                              }
                              className={`rounded-xl border px-3.5 py-3 text-left text-xs font-semibold transition ${
                                marcada
                                  ? "border-[#2563EB] bg-blue-50/70 text-[#0F294A] ring-2 ring-blue-500/15"
                                  : "border-slate-200 bg-slate-50/50 text-slate-600 hover:border-slate-300"
                              }`}
                            >
                              {op.etiqueta}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                <h2 className="text-base font-bold text-[#0F294A]">Requisitos estandarizados</h2>
                <p className="mt-1 text-xs text-slate-500">
                  Este trámite no requiere preguntas condicionales adicionales. Puedes iniciar el cruce estatal de inmediato.
                </p>
              </div>
            )}

            {/* [FASE 2] InmuebleSelector comentado temporalmente en modelo base SAIME/SAREN/SENIAT */}

            {pedirUbicacion && usuario && !usuario.direccion && (
              <UbicacionPerfilForm
                titulo="Registra tu ubicación"
                descripcion="Este trámite requiere conocer tu ubicación para asignarte atención y sede cercana."
                onGuardado={(actualizado) => {
                  setUsuario(actualizado);
                  setPedirUbicacion(false);
                  setError(null);
                }}
              />
            )}

            <button
              type="button"
              onClick={handleIniciarExpedienteYCruce}
              disabled={procesandoPaso}
              className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-[#2563EB] px-6 py-4 text-sm font-bold text-white shadow-lg shadow-blue-500/20 transition hover:bg-blue-700 disabled:opacity-60"
            >
              {procesandoPaso ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Creando expediente y consultando entes del Estado...
                </>
              ) : (
                <>
                  Iniciar expediente y validar con el ente
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </div>

          {/* Panel lateral: Requisitos + Aranceles calculados en vivo */}
          <aside className="space-y-4 lg:col-span-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-[#0F294A]">
                  Recaudos para tu caso
                </h3>
                {evaluando && <Loader2 className="h-3.5 w-3.5 animate-spin text-slate-400" />}
              </div>

              <div className="mt-3 space-y-2.5">
                {evaluacion?.requisitos.map((req) => (
                  <div
                    key={req.id}
                    className="rounded-xl border border-slate-100 bg-slate-50/70 p-3"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs font-semibold text-[#0F294A]">{req.nombre}</span>
                      {req.interoperable ? (
                        <span className="shrink-0 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                          Validado por {req.institucion_emisora}
                        </span>
                      ) : (
                        <span className="shrink-0 rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                          Digital ({req.formatos_permitidos})
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">{req.descripcion}</p>
                  </div>
                ))}
              </div>
            </div>

            {evaluacion && evaluacion.conceptos_pago.length > 0 && (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-sm font-bold text-[#0F294A]">Aranceles y exoneraciones</h3>
                <div className="mt-3 space-y-2">
                  {evaluacion.conceptos_pago.map((c) => (
                    <div
                      key={c.id}
                      className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2 text-xs"
                    >
                      <span className="font-medium text-slate-700">{c.nombre}</span>
                      <span
                        className={`font-mono font-bold ${
                          c.es_exoneracion ? "text-emerald-600" : "text-[#0F294A]"
                        }`}
                      >
                        {c.monto} {c.moneda}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </aside>
        </div>
      )}

      {/* PASO 2: Resultados de Interoperabilidad Multi-Ente */}
      {paso === 2 && solicitud && (
        <div className="animate-step-enter mt-6 space-y-6">
          <div className="rounded-3xl border border-emerald-200 bg-gradient-to-br from-emerald-50/90 to-white p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-800">
                  <ShieldCheck className="h-4 w-4" />
                  Validación directa con el ente completada
                </span>
                <h2 className="mt-3 text-xl font-bold text-[#0F294A]">
                  Expediente <span className="font-mono">{solicitud.codigo_expediente}</span>
                </h2>
                <p className="mt-1 text-sm text-slate-600">
                  {cruce ? (
                    <>
                      De <strong>{cruce.total_requisitos}</strong> recaudos tradicionales,{" "}
                      <strong className="text-emerald-700">
                        {cruce.exonerados_interoperabilidad} fueron validados automáticamente
                      </strong>{" "}
                      con los entes emisores. Solo debes adjuntar{" "}
                      <strong>{cruce.pendientes_por_adjuntar}</strong> en formato digital.
                    </>
                  ) : (
                    "Consultando entes del Estado..."
                  )}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setPaso(3)}
                className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
              >
                Continuar a carga de recaudos y QR
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {cruce?.detalle.map((item) => (
              <div
                key={item.documento_id}
                className={`rounded-2xl border p-4 ${
                  item.exonerado
                    ? "border-emerald-200 bg-emerald-50/40"
                    : "border-slate-200 bg-white"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-sm font-bold text-[#0F294A]">{item.requisito}</p>
                    {item.ente_emisor && (
                      <p className="text-[11px] font-semibold text-slate-500">
                        Ente consultado: {item.ente_emisor}
                      </p>
                    )}
                  </div>
                  <EstadoBadge codigo={item.estado} />
                </div>
                <p className="mt-2 text-xs text-slate-600">{item.mensaje}</p>
                {item.codigo_verificacion && (
                  <p className="mt-1 font-mono text-[10px] text-emerald-700">
                    Código de verificación: {item.codigo_verificacion}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PASO 3: Carga de documentos faltantes y comprobante QR */}
      {paso === 3 && solicitud && (
        <div className="animate-step-enter mt-6 grid gap-6 lg:grid-cols-5">
          <div className="space-y-4 lg:col-span-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <h2 className="text-base font-bold text-[#0F294A]">
                Carpeta Digital de Recaudos
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Se creará un código único para cada documento que subas, manteniéndolo protegido durante todo el trámite.
              </p>

              <div className="mt-5 space-y-3">
                {solicitud.documentos.map((doc) => {
                  const exonerado = doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
                  const cargadoOAprobado = ["CARGADO", "APROBADO", "EN_REVISION"].includes(
                    doc.estado.codigo
                  );

                  return (
                    <div
                      key={doc.id}
                      className={`rounded-2xl border p-4 ${
                        exonerado
                          ? "border-emerald-200 bg-emerald-50/40"
                          : "border-slate-200 bg-slate-50/40"
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-bold text-[#0F294A]">
                            {doc.requisito_nombre}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            Formatos: {doc.formatos_permitidos} · Máx. {doc.tamano_max_mb} MB
                          </p>
                        </div>
                        <EstadoBadge codigo={doc.estado.codigo} nombre={doc.estado.nombre} />
                      </div>

                      {exonerado ? (
                        <p className="mt-2 flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                          <CheckCircle2 className="h-4 w-4" />
                          {doc.observacion_revision || "Validado automáticamente por interoperabilidad."}
                        </p>
                      ) : (
                        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                          <div className="text-xs text-slate-600">
                            {cargadoOAprobado ? (
                              <span className="inline-flex items-center gap-1.5 font-medium text-blue-700">
                                <FileCheck2 className="h-4 w-4" />
                                {doc.nombre_original} · Código único: {doc.sha256_hash.slice(0, 10).toUpperCase()}
                              </span>
                            ) : (
                              <span>Adjunta el archivo digital correspondiente.</span>
                            )}
                          </div>

                          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-[#2563EB] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-blue-700">
                            {subiendoDocId === doc.requisito_id ? (
                              <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            ) : (
                              <FileUp className="h-3.5 w-3.5" />
                            )}
                            {cargadoOAprobado ? "Reemplazar archivo" : "Subir archivo"}
                            <input
                              type="file"
                              accept=".pdf,.jpg,.jpeg,.png"
                              className="hidden"
                              disabled={subiendoDocId === doc.requisito_id}
                              onChange={(e) =>
                                handleSubirArchivo(doc.requisito_id, e.target.files?.[0])
                              }
                            />
                          </label>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          <aside className="space-y-4 lg:col-span-2">
            <QrExpedienteCard
              codigoExpediente={solicitud.codigo_expediente}
              qrTokenHash={solicitud.qr_token_hash}
              tramiteTitulo={solicitud.tramite_titulo}
              institucionSiglas={solicitud.institucion}
            />

            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="text-sm font-bold text-[#0F294A]">¿Qué sigue ahora?</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Al completar los recaudos faltantes, tu expediente pasa automáticamente a{" "}
                <strong>En revisión documental</strong>. Desde <strong>Mi Panel</strong> podrás ver el tracking en tiempo real y agendar tu cita presencial cuando sea pre-validado.
              </p>
              <Link
                href={`/mi-panel?expediente=${solicitud.id}`}
                className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0F294A] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800"
              >
                Abrir en Mi Panel y ver estados
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </aside>
        </div>
      )}

      <AuthGateModal
        abierto={mostrarAuth}
        onCerrar={() => setMostrarAuth(false)}
        onAutenticado={(u) => {
          setUsuario(u);
          setMostrarAuth(false);
        }}
      />
    </main>
  );
}
