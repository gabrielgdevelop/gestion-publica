"use client";

import { ArrowRight, Loader2 } from "lucide-react";
import { UbicacionPerfilForm } from "@/modules/auth/components/UbicacionPerfilForm";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import type {
  EvaluacionCasoResponse,
  TramiteDetalle,
} from "@/modules/motor-reglas/types/reglas.types";

interface AsistentePasoReglasProps {
  tramite: TramiteDetalle;
  usuario: UsuarioSesion | null;
  respuestas: Record<string, string>;
  evaluacion: EvaluacionCasoResponse | null;
  evaluando: boolean;
  pedirUbicacion: boolean;
  procesando: boolean;
  onCambiarRespuesta: (clave: string, valor: string) => void;
  onUbicacionGuardada: (actualizado: UsuarioSesion) => void;
  onIniciarExpediente: () => void;
}

export function AsistentePasoReglas({
  tramite,
  usuario,
  respuestas,
  evaluacion,
  evaluando,
  pedirUbicacion,
  procesando,
  onCambiarRespuesta,
  onUbicacionGuardada,
  onIniciarExpediente,
}: AsistentePasoReglasProps) {
  return (
    <div className="animate-step-enter mt-6 grid gap-6 lg:grid-cols-5">
      <div className="space-y-5 lg:col-span-3">
        {tramite.reglas.length > 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <h2 className="text-base font-bold text-[#0F294A]">Define tu caso exacto</h2>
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
                          onClick={() => onCambiarRespuesta(regla.clave, op.valor)}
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
              Este trámite no requiere preguntas condicionales adicionales. Puedes iniciar tu expediente de inmediato.
            </p>
          </div>
        )}

        {/* [FASE 2] InmuebleSelector reservado para trámites catastrales/inmobiliarios */}

        {pedirUbicacion && usuario && !usuario.direccion && (
          <UbicacionPerfilForm
            titulo="Registra tu ubicación"
            descripcion="Este trámite requiere conocer tu ubicación para asignarte atención y sede cercana."
            onGuardado={onUbicacionGuardada}
          />
        )}

        <button
          type="button"
          onClick={onIniciarExpediente}
          disabled={procesando}
          className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-[#2563EB] px-6 py-4 text-sm font-bold text-white shadow-lg shadow-blue-500/20 transition hover:bg-blue-700 disabled:opacity-60"
        >
          {procesando ? (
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

      <aside className="space-y-4 lg:col-span-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-[#0F294A]">Recaudos para tu caso</h3>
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
  );
}
