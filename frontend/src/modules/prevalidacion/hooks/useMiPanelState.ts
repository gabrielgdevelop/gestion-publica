"use client";

import { useEffect, useState } from "react";
import {
  SESION_EVENTO,
  apiAuthFetch,
  hidratarSesion,
  obtenerUsuarioActual,
} from "@/core/api/apiClient";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import type { ResumenAlertasVencimiento } from "../components/AlertaVencimientosBanner";
import {
  obtenerDetalleTramite,
  obtenerSedesInstitucion,
} from "@/modules/motor-reglas/services/tramiteDetalle.service";
import type { SedeInstitucion } from "@/modules/motor-reglas/types/reglas.types";
import {
  agendarCitaTaquilla,
  obtenerDetalleSolicitud,
  obtenerMisSolicitudes,
  subirDocumentoSolicitud,
} from "../services/expedientes.service";
import type { SolicitudTramite } from "../types/expediente.types";
import { BLOQUES_HORARIOS } from "../components/ExpedienteCitaCard";

export function useMiPanelState() {
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(null);
  const [mostrarAuth, setMostrarAuth] = useState(false);

  const [solicitudes, setSolicitudes] = useState<SolicitudTramite[]>([]);
  const [alertasVencimiento, setAlertasVencimiento] = useState<ResumenAlertasVencimiento | null>(
    null
  );
  const [seleccionadaId, setSeleccionadaId] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [subiendoDocId, setSubiendoDocId] = useState<string | null>(null);

  const [sedes, setSedes] = useState<SedeInstitucion[]>([]);
  const [sedeId, setSedeId] = useState("");
  const [fechaCita, setFechaCita] = useState("");
  const [bloqueHorario, setBloqueHorario] = useState(BLOQUES_HORARIOS[1]);
  const [agendando, setAgendando] = useState(false);

  const cargarSolicitudes = async () => {
    setCargando(true);
    setError(null);
    try {
      const [lista, resumenAlertas] = await Promise.all([
        obtenerMisSolicitudes(),
        apiAuthFetch<ResumenAlertasVencimiento>("/tramites/boveda/vencimientos/").catch(() => null),
      ]);
      setSolicitudes(lista);
      setAlertasVencimiento(resumenAlertas);
      const paramExp =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("expediente")
          : null;
      if (paramExp && lista.some((s) => s.id === paramExp)) {
        setSeleccionadaId(paramExp);
      } else if (seleccionadaId && !lista.some((s) => s.id === seleccionadaId)) {
        setSeleccionadaId(null);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error cargando tus expedientes.");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    const sincronizar = () => {
      const u = obtenerUsuarioActual();
      setUsuario(u);
      if (u) cargarSolicitudes();
      else setCargando(false);
    };
    hidratarSesion().then((u) => {
      setUsuario(u);
      if (u) cargarSolicitudes();
      else setCargando(false);
    });
    window.addEventListener(SESION_EVENTO, sincronizar);
    return () => window.removeEventListener(SESION_EVENTO, sincronizar);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const activa = seleccionadaId ? solicitudes.find((s) => s.id === seleccionadaId) || null : null;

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

  return {
    usuario,
    setUsuario,
    mostrarAuth,
    setMostrarAuth,
    solicitudes,
    alertasVencimiento,
    activa,
    setSeleccionadaId,
    cargando,
    error,
    setError,
    subiendoDocId,
    sedes,
    sedeId,
    setSedeId,
    fechaCita,
    setFechaCita,
    bloqueHorario,
    setBloqueHorario,
    agendando,
    cargarSolicitudes,
    handleSubirReemplazo,
    handleAgendarCita,
  };
}
