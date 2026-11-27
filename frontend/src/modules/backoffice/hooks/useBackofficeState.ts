"use client";

import { useEffect, useState } from "react";
import { SESION_EVENTO, hidratarSesion, obtenerUsuarioActual } from "@/core/api/apiClient";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import { obtenerTramites } from "@/modules/catalogo/services/catalogo.service";
import type { TramiteResumen } from "@/modules/catalogo/types/catalogo.types";
import {
  obtenerDetalleTramite,
  obtenerSedesInstitucion,
} from "@/modules/motor-reglas/services/tramiteDetalle.service";
import type { SedeInstitucion } from "@/modules/motor-reglas/types/reglas.types";
import type { SolicitudTramite } from "@/modules/prevalidacion/types/expediente.types";
import {
  agendarCitaBackoffice,
  autorizarCitaSuperiorBackoffice,
  cambiarEstadoExpedienteBackoffice,
  listarSolicitudesBackoffice,
  listarTiposEntidad,
  obtenerDetalleBackoffice,
  revisarDocumentoBackoffice,
  verificarPagoMovilBackoffice,
} from "../services/backoffice.service";
import type { SeccionBackoffice } from "../components/BackofficeSidebar";
import type { TipoEntidadCatalogo } from "../types/backoffice.types";

export function useBackofficeState() {
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  const [tab, setTab] = useState<SeccionBackoffice>("expedientes");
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
  const [tramites, setTramites] = useState<TramiteResumen[]>([]);
  const [sedesCita, setSedesCita] = useState<SedeInstitucion[]>([]);

  const esAdminGlobal = Boolean(
    usuario?.asignaciones?.some((a) => a.rol.codigo === "ADMIN_GLOBAL")
  );
  const puedeAprobarDocs = Boolean(
    esAdminGlobal || usuario?.asignaciones?.some((a) => a.rol.puede_aprobar_docs)
  );
  const puedeVersionar = Boolean(
    esAdminGlobal || usuario?.asignaciones?.some((a) => a.rol.puede_versionar_tramites)
  );
  const puedeAutogestionEjecutiva = Boolean(
    usuario?.asignaciones?.some(
      (a) => a.rol.puede_autogestion_ejecutiva || a.rol.codigo === "PRESIDENTE_INSTITUCION"
    )
  );
  const esInspector = Boolean(
    usuario?.asignaciones?.some((a) => a.rol.solo_lectura_auditoria || a.rol.es_ministro_master)
  );
  const esMaster = Boolean(usuario?.asignaciones?.some((a) => a.rol.es_ministro_master));
  const esSuperior = Boolean(
    esAdminGlobal ||
      usuario?.asignaciones?.some((a) =>
        ["JEFE_SEDE_DIRECTOR", "PRESIDENTE_INSTITUCION", "ADMIN_GLOBAL"].includes(a.rol.codigo)
      )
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
      if (activaId && !lista.some((s) => s.id === activaId)) {
        setActivaId(null);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error cargando la bandeja institucional.");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    const sincronizar = () => setUsuario(obtenerUsuarioActual());
    hidratarSesion().then((u) => {
      setUsuario(u);
      if (!u?.es_funcionario) setCargando(false);
    });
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

  const activa = activaId ? solicitudes.find((s) => s.id === activaId) || null : null;

  useEffect(() => {
    if (!activa) {
      setSedesCita([]);
      return;
    }
    const esDigital = (activa.tramite_canal || "").toLowerCase().includes("100% digital");
    if (
      esDigital ||
      !["PREVALIDADA_QR", "PREVALIDADO_QR", "CITA_AGENDADA"].includes(activa.estado_actual.codigo)
    ) {
      setSedesCita([]);
      return;
    }
    obtenerDetalleTramite(activa.tramite_slug)
      .then((det) => obtenerSedesInstitucion(det.institucion.id))
      .then(setSedesCita)
      .catch(() => setSedesCita([]));
  }, [activa?.id, activa?.estado_actual.codigo, activa?.tramite_slug, activa?.tramite_canal]);

  const handleRevisarDoc = async (docId: string, estadoCodigo: "APROBADO" | "RECHAZADO") => {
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
      await revisarDocumentoBackoffice(docId, estadoCodigo, obs || "Documento verificado y conforme.");
      const det = await obtenerDetalleBackoffice(activa.id);
      setSolicitudes((prev) => prev.map((s) => (s.id === activa.id ? det : s)));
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

  const handleVerificarPago = async (
    codigoOrden: string,
    aprobar: boolean,
    observacion = ""
  ) => {
    if (!activa) return;
    setError(null);
    setMensajeExito(null);
    setProcesandoId(`pago:${codigoOrden}`);
    try {
      const res = await verificarPagoMovilBackoffice(codigoOrden, aprobar, observacion);
      const det = await obtenerDetalleBackoffice(activa.id);
      setSolicitudes((prev) => prev.map((s) => (s.id === activa.id ? det : s)));
      setMensajeExito(
        res.mensaje ||
          (aprobar
            ? "Pago Móvil validado correctamente."
            : "Pago Móvil rechazado. El ciudadano podrá reportarlo nuevamente.")
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo verificar el Pago Móvil.");
    } finally {
      setProcesandoId(null);
    }
  };

  const handleAgendarCitaBackoffice = async (payload: {
    sede_id: string;
    fecha: string;
    bloque_horario: string;
    observacion?: string;
  }) => {
    if (!activa) return;
    setError(null);
    setMensajeExito(null);
    setProcesandoId("CITA_AGENDADA");
    try {
      const updated = await agendarCitaBackoffice(activa.id, payload);
      setSolicitudes((prev) => prev.map((s) => (s.id === activa.id ? updated : s)));
      if (updated.cita_taquilla?.estado_cita === "PENDIENTE_SUPERIOR") {
        setMensajeExito(
          "La fecha propuesta supera 1 año: fue enviada a revisión de tu superior antes de notificarse al ciudadano."
        );
      } else {
        setMensajeExito(
          `Cita asignada y notificada al ciudadano (${payload.fecha} · ${payload.bloque_horario}).`
        );
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo asignar la cita presencial.");
    } finally {
      setProcesandoId(null);
    }
  };

  const handleAutorizarCitaSuperior = async (payload: {
    aprobar: boolean;
    nueva_fecha?: string;
    nuevo_bloque_horario?: string;
    observacion?: string;
  }) => {
    if (!activa) return;
    setError(null);
    setMensajeExito(null);
    setProcesandoId("AUTORIZAR_CITA_SUPERIOR");
    try {
      const updated = await autorizarCitaSuperiorBackoffice(activa.id, payload);
      setSolicitudes((prev) => prev.map((s) => (s.id === activa.id ? updated : s)));
      setMensajeExito(
        payload.aprobar
          ? "Cita mayor a 1 año autorizada y notificada al ciudadano."
          : `Fecha corregida al ${updated.cita_taquilla?.fecha || payload.nueva_fecha} y notificada al ciudadano.`
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "No se pudo resolver la autorización de la cita.");
    } finally {
      setProcesandoId(null);
    }
  };

  const recargarTramites = async (msg: string) => {
    setError(null);
    setMensajeExito(msg);
    const lista = await obtenerTramites();
    setTramites(lista);
  };

  const recargarExpedienteActivo = async (msg: string) => {
    setError(null);
    setMensajeExito(msg);
    if (!activa) {
      await cargarBandeja();
      return;
    }
    try {
      const det = await obtenerDetalleBackoffice(activa.id);
      setSolicitudes((prev) => prev.map((s) => (s.id === activa.id ? det : s)));
    } catch {
      await cargarBandeja();
    }
  };

  const siglasAsignadas = new Set(usuario?.asignaciones?.map((a) => a.institucion.siglas) || []);
  const tramitesEditables = esAdminGlobal
    ? tramites
    : tramites.filter((t) => siglasAsignadas.has(t.institucion.siglas));

  return {
    usuario,
    setUsuario,
    mostrarAuth,
    setMostrarAuth,
    tab,
    setTab,
    busqueda,
    setBusqueda,
    filtroEstado,
    setFiltroEstado,
    filtroTipoEntidad,
    setFiltroTipoEntidad,
    tiposEntidad,
    solicitudes,
    activa,
    setActivaId,
    cargando,
    error,
    setError,
    mensajeExito,
    notasDoc,
    setNotasDoc,
    notaEstado,
    setNotaEstado,
    procesandoId,
    esAdminGlobal,
    puedeAprobarDocs,
    puedeVersionar,
    puedeAutogestionEjecutiva,
    esInspector,
    esMaster,
    esSuperior,
    tramitesEditables,
    sedesCita,
    cargarBandeja,
    handleRevisarDoc,
    handleCambiarEstado,
    handleVerificarPago,
    handleAgendarCitaBackoffice,
    handleAutorizarCitaSuperior,
    recargarTramites,
    recargarExpedienteActivo,
  };
}
