"use client";

import { ArrowRight, CheckCircle2, ClipboardList, FileText, Loader2 } from "lucide-react";
import { UbicacionPerfilForm } from "@/modules/auth/components/UbicacionPerfilForm";
import type { UsuarioSesion } from "@/modules/auth/types/auth.types";
import type {
  EvaluacionCasoResponse,
  TramiteDetalle,
} from "@/modules/motor-reglas/types/reglas.types";
import { AsistenteResumenCobro } from "./AsistenteResumenCobro";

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
  const requisitos = evaluacion?.requisitos ?? [];
  const conceptosPago = evaluacion?.conceptos_pago ?? [];

  return (
    <div className="animate-step-enter mt-6 space-y-5">
      {/* 1. Configuración del caso */}
      {tramite.reglas.length > 0 ? (
        <section className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-7">
          <h2 className="text-base font-bold text-[#0F294A]">Define tu caso</h2>
          <p className="mt-1 text-xs text-slate-500">
            Elige las opciones que corresponden a tu situación para mostrar los recaudos y costos exactos.
          </p>

          <div className="mt-5 grid gap-5 md:grid-cols-2">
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
                        className={`rounded-2xl border px-3.5 py-3 text-left text-xs font-semibold transition ${
                          marcada
                            ? "border-[#2563EB] bg-[#2563EB]/5 text-[#0F294A] ring-2 ring-[#2563EB]/15"
                            : "border-slate-200 bg-[#F8FAFC] text-slate-600 hover:border-slate-300"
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
        </section>
      ) : (
        <section className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-7">
          <h2 className="text-base font-bold text-[#0F294A]">Requisitos estandarizados</h2>
          <p className="mt-1 text-xs text-slate-500">
            Este trámite aplica por igual para todos los solicitantes. Revisa los recaudos y el resumen de cobro antes de comenzar.
          </p>
        </section>
      )}

      {/* 2. Explicación y recaudos necesarios (independiente y ANTES del cobro) */}
      <section className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-7">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-slate-100 text-[#0F294A]">
              <ClipboardList className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#0F294A]">
                Qué documentos necesitarás ({requisitos.length})
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Los recaudos marcados como validados los verificamos directo con el ente; los digitales los subes en el siguiente paso.
              </p>
            </div>
          </div>
          {evaluando && <Loader2 className="h-4 w-4 animate-spin text-[#2563EB]" />}
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {requisitos.map((req) => (
            <div
              key={req.id}
              className={`rounded-2xl border p-4 ${
                req.interoperable
                  ? "border-emerald-200/70 bg-emerald-50/30"
                  : "border-slate-200/80 bg-[#F8FAFC]"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#0F294A]">
                  {req.interoperable ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                  ) : (
                    <FileText className="h-4 w-4 shrink-0 text-[#2563EB]" />
                  )}
                  {req.nombre}
                </span>
                {req.interoperable ? (
                  <span className="shrink-0 whitespace-nowrap rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                    Validado por {req.institucion_emisora}
                  </span>
                ) : (
                  <span className="shrink-0 whitespace-nowrap rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
                    {req.formatos_permitidos}
                  </span>
                )}
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">{req.descripcion}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 3. Resumen de cobro independiente (sin empujar columnas ni partir montos) */}
      <AsistenteResumenCobro
        conceptos={conceptosPago}
        costoBaseTexto={tramite.costo_base}
      />

      {pedirUbicacion && usuario && !usuario.direccion && (
        <UbicacionPerfilForm
          titulo="Registra tu ubicación"
          descripcion="Este trámite requiere conocer tu ubicación para asignarte atención y sede cercana."
          onGuardado={onUbicacionGuardada}
        />
      )}

      {/* Acción principal */}
      <div className="flex justify-end pt-1">
        <button
          type="button"
          onClick={onIniciarExpediente}
          disabled={procesando}
          className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#2563EB] px-7 py-4 text-sm font-bold text-white shadow-[0_8px_24px_rgba(37,99,235,0.28)] transition hover:bg-blue-700 active:scale-[0.99] disabled:opacity-60 sm:w-auto"
        >
          {procesando ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Creando expediente y validando con el ente...
            </>
          ) : (
            <>
              Iniciar expediente y validar con el ente
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </div>
    </div>
  );
}
