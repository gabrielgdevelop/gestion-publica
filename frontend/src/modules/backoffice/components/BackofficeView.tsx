"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  Download,
  FileCheck2,
  GitBranch,
  History,
  Loader2,
  QrCode,
  Search,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { SESION_EVENTO, obtenerUsuarioGuardado } from "@/core/api/apiClient";
import { CustomSelect } from "@/core/ui/CustomSelect";
import { EstadoBadge } from "@/core/ui/EstadoBadge";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import { obtenerTramites } from "@/modules/catalogo/services/catalogo.service";
import type { TramiteResumen } from "@/modules/catalogo/types/catalogo.types";
import type { SolicitudTramite } from "@/modules/prevalidacion/types/expediente.types";
import { descargarDocumentoSeguro } from "@/modules/prevalidacion/services/expedientes.service";
import {
  cambiarEstadoExpedienteBackoffice,
  listarSolicitudesBackoffice,
  listarTiposEntidad,
  obtenerDetalleBackoffice,
  revisarDocumentoBackoffice,
  versionarTramiteBackoffice,
} from "../services/backoffice.service";
import type { TipoEntidadCatalogo } from "../types/backoffice.types";

const ESTADOS_FILTRO = [
  "",
  "BORRADOR",
  "EN_REVISION_DOCS",
  "OBSERVADA",
  "PREVALIDADA_QR",
  "CITA_AGENDADA",
  "EN_TAQUILLA",
  "APROBADA",
  "RECHAZADA",
  "FINALIZADA",
];

const SIGUIENTES_ESTADOS: Record<string, { codigo: string; etiqueta: string; tono: string }[]> = {
  PREVALIDADA_QR: [{ codigo: "EN_TAQUILLA", etiqueta: "Recibir en Taquilla", tono: "bg-indigo-600 hover:bg-indigo-700" }],
  CITA_AGENDADA: [{ codigo: "EN_TAQUILLA", etiqueta: "Atender Cita en Taquilla", tono: "bg-indigo-600 hover:bg-indigo-700" }],
  EN_TAQUILLA: [
    { codigo: "APROBADA", etiqueta: "Emitir Aprobación", tono: "bg-emerald-600 hover:bg-emerald-700" },
    { codigo: "RECHAZADA", etiqueta: "Rechazar Expediente", tono: "bg-rose-600 hover:bg-rose-700" },
  ],
  APROBADA: [{ codigo: "FINALIZADA", etiqueta: "Marcar Entregado / Finalizar", tono: "bg-[#0F294A] hover:bg-slate-800" }],
};

export function BackofficeView() {
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  const [tab, setTab] = useState<"expedientes" | "versionado">("expedientes");
  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState("");
  const [filtroTipoEntidad, setFiltroTipoEntidad] = useState("");
  const [tiposEntidad, setTiposEntidad] = useState<TipoEntidadCatalogo[]>([]);

  const [solicitudes, setSolicitudes] = useState<SolicitudTramite[]>([]);
  const [activaId, setActivaId] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mensajeExito, setMensajeExito] = useState<string | null>(null);

  const [notasDoc, setNotasDoc] = useState<Record<string, string>>({});
  const [notaEstado, setNotaEstado] = useState("");
  const [procesandoId, setProcesandoId] = useState<string | null>(null);

  // Versionado de trámites
  const [tramites, setTramites] = useState<TramiteResumen[]>([]);
  const [tramiteEditar, setTramiteEditar] = useState<TramiteResumen | null>(null);
  const [formTiempo, setFormTiempo] = useState("");
  const [formCosto, setFormCosto] = useState("");
  const [formDesc, setFormDesc] = useState("");
  const [versionando, setVersionando] = useState(false);

  const esAdminGlobal = Boolean(
    usuario?.asignaciones?.some((a) => a.rol.codigo === "ADMIN_GLOBAL")
  );
  const puedeAprobarDocs = Boolean(
    esAdminGlobal || usuario?.asignaciones?.some((a) => a.rol.puede_aprobar_docs)
  );
  const puedeVersionar = Boolean(
    esAdminGlobal || usuario?.asignaciones?.some((a) => a.rol.puede_versionar_tramites)
  );

  const cargarBandeja = async () => {
    setCargando(true);
    setError(null);
    try {
      const lista = await listarSolicitudesBackoffice({
        q: busqueda.trim() || undefined,
        estado: filtroEstado || undefined,
        tipo_entidad: filtroTipoEntidad || undefined,
      });
      setSolicitudes(lista);
      if (lista.length > 0 && (!activaId || !lista.some((s) => s.id === activaId))) {
        setActivaId(lista[0].id);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error cargando la bandeja institucional.");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioGuardado());
    sincronizar();
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => window.removeEventListener(SESION_EVENTO, sincronizar);
  }, []);

  useEffect(() => {
    if (!usuario?.es_funcionario) {
      setCargando(false);
      return;
    }
    cargarBandeja();
    listarTiposEntidad().then(setTiposEntidad).catch(() => {});
    obtenerTramites().then(setTramites).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [usuario?.uuid, filtroEstado, filtroTipoEntidad]);

  const activa = solicitudes.find((s) => s.id === activaId) || solicitudes[0] || null;

  const refrescarActiva = async (solicitudId: string) => {
    const det = await obtenerDetalleBackoffice(solicitudId);
    setSolicitudes((prev) => prev.map((s) => (s.id === solicitudId ? det : s)));
  };

  const handleRevisarDoc = async (
    docId: string,
    estadoCodigo: "APROBADO" | "RECHAZADO"
  ) => {
    if (!activa) return;
    const obs = (notasDoc[docId] || "").trim();
    if (estadoCodigo === "RECHAZADO" && !obs) {
      setError("Para rechazar un recaudo debes escribir el motivo de la observación.");
      return;
    }
    setError(null);
    setMensajeExito(null);
    setProcesandoId(docId);
    try {
      await revisarDocumentoBackoffice(
        docId,
        estadoCodigo,
        obs || "Documento verificado y conforme."
      );
      await refrescarActiva(activa.id);
      setMensajeExito(`Recaudo actualizado a ${estadoCodigo}.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo revisar el documento.");
    } finally {
      setProcesandoId(null);
    }
  };

  const handleCambiarEstado = async (estadoCodigo: string) => {
    if (!activa) return;
    setError(null);
    setMensajeExito(null);
    setProcesandoId(estadoCodigo);
    try {
      const updated = await cambiarEstadoExpedienteBackoffice(
        activa.id,
        estadoCodigo,
        notaEstado.trim()
      );
      setSolicitudes((prev) => prev.map((s) => (s.id === activa.id ? updated : s)));
      setNotaEstado("");
      setMensajeExito(`Expediente actualizado a ${updated.estado_actual.nombre}.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo ejecutar la transición.");
    } finally {
      setProcesandoId(null);
    }
  };

  const handleSeleccionarTramiteVersionar = (t: TramiteResumen) => {
    setTramiteEditar(t);
    setFormTiempo(t.tiempo_estimado || "");
    setFormCosto(t.costo_base || "");
    setFormDesc(t.descripcionCorta || "");
  };

  const handleVersionar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tramiteEditar) return;
    setError(null);
    setMensajeExito(null);
    setVersionando(true);
    try {
      const actualizado = await versionarTramiteBackoffice(tramiteEditar.slug, {
        tiempo_estimado: formTiempo,
        costo_base: formCosto,
        descripcion_corta: formDesc,
      });
      setMensajeExito(
        `Trámite '${actualizado.titulo}' actualizado a la versión ${actualizado.version}.`
      );
      const lista = await obtenerTramites();
      setTramites(lista);
      setTramiteEditar(null);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo versionar el trámite.");
    } finally {
      setVersionando(false);
    }
  };

  if (!usuario) {
    return (
      <main className="mx-auto max-w-xl px-4 py-20 text-center">
        <ShieldCheck className="mx-auto h-10 w-10 text-[#2563EB]" />
        <h1 className="mt-4 text-2xl font-bold text-[#0F294A]">Backoffice Institucional</h1>
        <p className="mt-2 text-sm text-slate-600">
          Ingresa con tu correo oficial para auditar expedientes de tu entidad, verificar códigos QR en taquilla y versionar trámites.
        </p>
        <button
          type="button"
          onClick={() => setMostrarAuth(true)}
          className="mt-6 rounded-xl bg-[#0F294A] px-5 py-3 text-sm font-semibold text-white"
        >
          Iniciar sesión de funcionario
        </button>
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

  if (!usuario.es_funcionario) {
    return (
      <main className="mx-auto max-w-xl px-4 py-20 text-center">
        <ShieldAlert className="mx-auto h-10 w-10 text-amber-500" />
        <h1 className="mt-4 text-xl font-bold text-[#0F294A]">Acceso restringido a funcionarios</h1>
        <p className="mt-2 text-sm text-slate-600">
          Tu cuenta actual ({usuario.email}) opera en contexto <strong>{usuario.rol_contexto}</strong> y no posee asignaciones institucionales activas.
        </p>
      </main>
    );
  }

  const siglasAsignadas = new Set(usuario.asignaciones?.map((a) => a.institucion.siglas) || []);
  const tramitesEditables = esAdminGlobal
    ? tramites
    : tramites.filter((t) => siglasAsignadas.has(t.institucion.siglas));

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Encabezado con contexto institucional del funcionario */}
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
              {usuario.asignaciones?.map((asig) => (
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

          <div className="flex rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setTab("expedientes")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                tab === "expedientes" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
              }`}
            >
              <QrCode className="h-3.5 w-3.5" />
              Expedientes ({solicitudes.length})
            </button>
            {puedeVersionar && (
              <button
                type="button"
                onClick={() => setTab("versionado")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                  tab === "versionado" ? "bg-white text-[#0F294A] shadow-xs" : "text-slate-600"
                }`}
              >
                <GitBranch className="h-3.5 w-3.5" />
                Versionar Trámites
              </button>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {mensajeExito && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {mensajeExito}
        </div>
      )}

      {tab === "expedientes" ? (
        <>
          {/* Barra de búsqueda / escaneo QR + filtros */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              cargarBandeja();
            }}
            className="mt-5 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-12"
          >
            <div className="relative sm:col-span-5">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={busqueda}
                onChange={(e) => setBusqueda(e.target.value)}
                placeholder="Código expediente QR, cédula, RIF o nombre..."
                className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
              />
            </div>

            <CustomSelect
              compact
              className="sm:col-span-3"
              ariaLabel="Filtrar por estado"
              value={filtroEstado}
              onChange={setFiltroEstado}
              placeholder="Todos los estados"
              options={[
                { value: "", label: "Todos los estados" },
                ...ESTADOS_FILTRO.filter(Boolean).map((est) => ({
                  value: est,
                  label: est.replaceAll("_", " "),
                })),
              ]}
            />

            {esAdminGlobal && (
              <CustomSelect
                compact
                className="sm:col-span-2"
                ariaLabel="Filtrar por tipo de entidad"
                value={filtroTipoEntidad}
                onChange={setFiltroTipoEntidad}
                placeholder="Todos los entes"
                options={[
                  { value: "", label: "Todos los entes" },
                  ...tiposEntidad.map((te) => ({ value: te.codigo, label: te.nombre })),
                ]}
              />
            )}

            <button
              type="submit"
              className={`rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 ${
                esAdminGlobal ? "sm:col-span-2" : "sm:col-span-4"
              }`}
            >
              Buscar expediente
            </button>
          </form>

          {cargando ? (
            <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
              <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" />
              Consultando expedientes de tu competencia...
            </div>
          ) : solicitudes.length === 0 ? (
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
                {solicitudes.map((sol) => (
                  <button
                    key={sol.id}
                    type="button"
                    onClick={() => setActivaId(sol.id)}
                    className={`w-full rounded-2xl border p-4 text-left transition ${
                      activa?.id === sol.id
                        ? "border-[#2563EB] bg-blue-50/40 ring-2 ring-blue-500/15"
                        : "border-slate-200 bg-white hover:border-slate-300"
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
                ))}
              </div>

              {activa && (
                <div className="space-y-5 lg:col-span-8">
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <span className="font-mono text-sm font-bold text-[#2563EB]">
                          {activa.codigo_expediente}
                        </span>
                        <h2 className="text-lg font-bold text-[#0F294A]">
                          {activa.tramite_titulo}
                        </h2>
                        <p className="text-xs text-slate-600">
                          Solicitante: <strong>{activa.solicitante.nombre}</strong> (
                          {activa.solicitante.documento}) · Reglas {activa.version_tramite}
                        </p>
                      </div>
                      <EstadoBadge
                        codigo={activa.estado_actual.codigo}
                        nombre={activa.estado_actual.nombre}
                        colorUi={activa.estado_actual.color_ui}
                      />
                    </div>

                    {/* Acciones de máquina de estados */}
                    {SIGUIENTES_ESTADOS[activa.estado_actual.codigo] && (
                      <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
                        <label className="block text-[11px] font-bold text-[#0F294A]">
                          Nota de actuación institucional (queda registrada en historial inmutable)
                        </label>
                        <input
                          type="text"
                          value={notaEstado}
                          onChange={(e) => setNotaEstado(e.target.value)}
                          placeholder="Ej. Verificado en taquilla con documento original..."
                          className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900"
                        />
                        <div className="mt-3 flex flex-wrap gap-2">
                          {SIGUIENTES_ESTADOS[activa.estado_actual.codigo].map((accion) => (
                            <button
                              key={accion.codigo}
                              type="button"
                              disabled={procesandoId === accion.codigo}
                              onClick={() => handleCambiarEstado(accion.codigo)}
                              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold text-white transition disabled:opacity-50 ${accion.tono}`}
                            >
                              {procesandoId === accion.codigo && (
                                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                              )}
                              {accion.etiqueta}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Revisión documental */}
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                    <h3 className="text-sm font-bold text-[#0F294A]">
                      Revisión Documental
                    </h3>
                    <div className="mt-3 space-y-3">
                      {activa.documentos.map((doc) => {
                        const esInteroperable =
                          doc.estado.codigo === "EXONERADO_INTEROPERABILIDAD";
                        const puedeRevisarEste =
                          puedeAprobarDocs &&
                          !esInteroperable &&
                          doc.estado.codigo !== "PENDIENTE" &&
                          !activa.estado_actual.es_estado_final;

                        return (
                          <div
                            key={doc.id}
                            className="rounded-xl border border-slate-200 bg-slate-50/40 p-4"
                          >
                            <div className="flex flex-wrap items-start justify-between gap-2">
                              <div>
                                <p className="text-xs font-bold text-[#0F294A]">
                                  {doc.requisito_nombre}
                                </p>
                                {doc.nombre_original && (
                                  <div className="mt-1 flex flex-wrap items-center gap-2">
                                    <span className="flex items-center gap-1 text-[11px] text-slate-600">
                                      <FileCheck2 className="h-3.5 w-3.5 text-blue-600" />
                                      {doc.nombre_original}
                                    </span>
                                    <button
                                      type="button"
                                      onClick={() =>
                                        descargarDocumentoSeguro(doc.id, doc.nombre_original).catch(
                                          (err: unknown) =>
                                            setError(
                                              err instanceof Error
                                                ? err.message
                                                : "Error descargando recaudo."
                                            )
                                        )
                                      }
                                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-[#0F294A] hover:bg-slate-50"
                                    >
                                      <Download className="h-3 w-3 text-[#2563EB]" />
                                      Ver / Descargar seguro
                                    </button>
                                  </div>
                                )}
                                {doc.sha256_hash && (
                                  <p className="mt-0.5 font-mono text-[10px] text-slate-400 break-all">
                                    Código único: {doc.sha256_hash.slice(0, 16).toUpperCase()}
                                  </p>
                                )}
                                {doc.observacion_revision && (
                                  <p className="mt-1 text-[11px] font-medium text-slate-700">
                                    Nota: {doc.observacion_revision}
                                  </p>
                                )}
                              </div>
                              <EstadoBadge
                                codigo={doc.estado.codigo}
                                nombre={doc.estado.nombre}
                              />
                            </div>

                            {puedeRevisarEste && (
                              <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center">
                                <input
                                  type="text"
                                  value={notasDoc[doc.id] || ""}
                                  onChange={(e) =>
                                    setNotasDoc((prev) => ({
                                      ...prev,
                                      [doc.id]: e.target.value,
                                    }))
                                  }
                                  placeholder="Observación de auditoría (obligatoria si rechazas)"
                                  className="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-900"
                                />
                                <div className="flex gap-1.5">
                                  <button
                                    type="button"
                                    disabled={procesandoId === doc.id}
                                    onClick={() => handleRevisarDoc(doc.id, "APROBADO")}
                                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                                  >
                                    <CheckCircle2 className="h-3.5 w-3.5" />
                                    Aprobar
                                  </button>
                                  <button
                                    type="button"
                                    disabled={procesandoId === doc.id}
                                    onClick={() => handleRevisarDoc(doc.id, "RECHAZADO")}
                                    className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                                  >
                                    <XCircle className="h-3.5 w-3.5" />
                                    Observar / Rechazar
                                  </button>
                                </div>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Historial de transiciones */}
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                    <div className="flex items-center gap-2">
                      <History className="h-4 w-4 text-[#2563EB]" />
                      <h3 className="text-sm font-bold text-[#0F294A]">Historial del expediente</h3>
                    </div>
                    <ol className="mt-3 space-y-2.5 text-xs">
                      {activa.historial_estados.map((h) => (
                        <li
                          key={h.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 px-3 py-2"
                        >
                          <div>
                            <EstadoBadge
                              codigo={h.estado_nuevo.codigo}
                              nombre={h.estado_nuevo.nombre}
                              colorUi={h.estado_nuevo.color_ui}
                            />
                            <span className="ml-2 text-slate-700">{h.observacion}</span>
                          </div>
                          <span className="text-[11px] text-slate-400">{h.actor_nombre}</span>
                        </li>
                      ))}
                    </ol>
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      ) : (
        /* Pestaña de Versionado de Trámites */
        <div className="mt-6 grid gap-6 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-6">
            {tramitesEditables.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => handleSeleccionarTramiteVersionar(t)}
                className={`w-full rounded-2xl border p-4 text-left transition ${
                  tramiteEditar?.id === t.id
                    ? "border-[#2563EB] bg-blue-50/40"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-[#2563EB]">{t.institucion.siglas}</span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-bold text-[#0F294A]">
                    {t.version}
                  </span>
                </div>
                <p className="mt-1 text-sm font-bold text-[#0F294A]">{t.titulo}</p>
                <p className="mt-0.5 text-xs text-slate-500">
                  {t.tiempo_estimado} · {t.costo_base}
                </p>
              </button>
            ))}
          </div>

          <div className="lg:col-span-6">
            {tramiteEditar ? (
              <form
                onSubmit={handleVersionar}
                className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs"
              >
                <h2 className="text-base font-bold text-[#0F294A]">
                  Publicar nueva versión de «{tramiteEditar.titulo}»
                </h2>
                <p className="text-xs text-slate-500">
                  Versión actual: <strong className="font-mono">{tramiteEditar.version}</strong>. Al guardar se incrementará automáticamente y quedará en AuditLog.
                </p>

                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Tiempo estimado
                  </label>
                  <input
                    type="text"
                    value={formTiempo}
                    onChange={(e) => setFormTiempo(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700">Costo base</label>
                  <input
                    type="text"
                    value={formCosto}
                    onChange={(e) => setFormCosto(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Descripción ciudadana
                  </label>
                  <textarea
                    rows={3}
                    value={formDesc}
                    onChange={(e) => setFormDesc(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900"
                  />
                </div>

                <button
                  type="submit"
                  disabled={versionando}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#0F294A] px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
                >
                  {versionando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  Publicar nueva versión
                </button>
              </form>
            ) : (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
                Selecciona un trámite de la lista para actualizar su ficha técnica y generar una nueva versión.
              </div>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
