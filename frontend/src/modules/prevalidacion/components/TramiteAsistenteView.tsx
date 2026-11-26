"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, Loader2 } from "lucide-react";
import { SESION_EVENTO, hidratarSesion, obtenerUsuarioActual } from "@/core/api/apiClient";
import { AuthGateModal } from "@/modules/auth/components/AuthGateModal";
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
import { AsistenteCabecera } from "./AsistenteCabecera";
import { AsistentePasoDocumentos } from "./AsistentePasoDocumentos";
import { AsistentePasoReglas } from "./AsistentePasoReglas";
import { AsistentePasoValidacion } from "./AsistentePasoValidacion";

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
    const sincronizar = () => setUsuario(obtenerUsuarioActual());
    sincronizar();
    hidratarSesion().then(setUsuario);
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
          if (r.opciones.length > 0) iniciales[r.clave] = r.opciones[0].valor;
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

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 transition hover:text-[#0F294A]"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Volver al catálogo
      </Link>

      <AsistenteCabecera tramite={tramite} solicitud={solicitud} paso={paso} />

      {error && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {paso === 1 && (
        <AsistentePasoReglas
          tramite={tramite}
          usuario={usuario}
          respuestas={respuestas}
          evaluacion={evaluacion}
          evaluando={evaluando}
          pedirUbicacion={pedirUbicacion}
          procesando={procesandoPaso}
          onCambiarRespuesta={(clave, valor) =>
            setRespuestas((prev) => ({ ...prev, [clave]: valor }))
          }
          onUbicacionGuardada={(actualizado) => {
            setUsuario(actualizado);
            setPedirUbicacion(false);
            setError(null);
          }}
          onIniciarExpediente={handleIniciarExpedienteYCruce}
        />
      )}

      {paso === 2 && solicitud && (
        <AsistentePasoValidacion
          solicitud={solicitud}
          cruce={cruce}
          onContinuar={() => setPaso(3)}
        />
      )}

      {paso === 3 && solicitud && (
        <AsistentePasoDocumentos
          solicitud={solicitud}
          subiendoDocId={subiendoDocId}
          onSubirArchivo={handleSubirArchivo}
        />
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
