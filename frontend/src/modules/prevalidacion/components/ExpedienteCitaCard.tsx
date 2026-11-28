"use client";

import { Building2, Calendar, CheckCircle2, Clock, Info, MapPin } from "lucide-react";
import type { SolicitudTramite } from "../types/expediente.types";

export const BLOQUES_HORARIOS = [
  "08:00 - 09:00",
  "09:00 - 10:00",
  "10:00 - 11:00",
  "11:00 - 12:00",
  "01:30 - 02:30",
  "02:30 - 03:30",
];

interface ExpedienteCitaCardProps {
  solicitud: SolicitudTramite;
}

const ETIQUETA_ESTADO_CITA: Record<string, { texto: string; clase: string }> = {
  PROGRAMADA: { texto: "Programada", clase: "bg-blue-50 text-[#1D4ED8]" },
  REPROGRAMADA: { texto: "Reprogramada", clase: "bg-amber-50 text-amber-800" },
  ATENDIDA: { texto: "Atendida en taquilla", clase: "bg-emerald-50 text-emerald-700" },
  NO_ASISTIO: { texto: "Inasistencia registrada", clase: "bg-rose-50 text-rose-700" },
  PENDIENTE_SUPERIOR: {
    texto: "En validación institucional",
    clase: "bg-amber-50 text-amber-800",
  },
};

export function ExpedienteCitaCard({ solicitud }: ExpedienteCitaCardProps) {
  const cod = solicitud.estado_actual.codigo;
  const cita = solicitud.cita_taquilla;
  const finalizado = [
    "APROBADO",
    "APROBADA",
    "FINALIZADA",
    "FINALIZADO",
    "RECHAZADA",
    "RECHAZADO",
  ].includes(cod);

  if (cita?.estado_cita === "PENDIENTE_SUPERIOR") {
    return (
      <section className="rounded-2xl border border-amber-200 bg-amber-50/60 p-6 shadow-xs">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-100 text-amber-800">
            <Info className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-amber-950">
              Cita en revisión por supervisión de {solicitud.institucion}
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-amber-900">
              Tu fecha de atención presencial está siendo evaluada por un superior de la institución para garantizar un plazo adecuado. Apenas se apruebe o ajuste la fecha definitiva, aparecerá aquí y recibirás un correo con el día, fecha, hora y sede.
            </p>
          </div>
        </div>
      </section>
    );
  }

  if (!cita) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-[#0F294A]">
            {finalizado ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <Info className="h-5 w-5 text-[#2563EB]" />}
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#0F294A]">Cita presencial en sede</h2>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              {finalizado
                ? `Este trámite ya concluyó su proceso (${solicitud.estado_actual.nombre}) sin requerir una nueva cita presencial.`
                : cod === "EN_TAQUILLA"
                  ? `Tu expediente ya está siendo atendido directamente en taquilla de ${solicitud.institucion}.`
                  : `La cita presencial es asignada directamente por un funcionario de ${solicitud.institucion} una vez validados tus recaudos. Apenas te asignen sede, fecha y bloque horario, aparecerá aquí y recibirás notificación por correo.`}
            </p>
          </div>
        </div>
      </section>
    );
  }

  const badge = ETIQUETA_ESTADO_CITA[cita.estado_cita] || ETIQUETA_ESTADO_CITA.PROGRAMADA;

  return (
    <section className="rounded-2xl border border-blue-200 bg-white p-5 shadow-xs sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
        <div className="flex items-center gap-2">
          <Calendar className="h-4 w-4 text-[#2563EB]" />
          <h2 className="text-sm font-bold text-[#0F294A]">
            Cita presencial asignada por {solicitud.institucion}
          </h2>
        </div>
        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${badge.clase}`}>
          {badge.texto}
        </span>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        <div className="rounded-xl bg-slate-50 p-3.5">
          <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
            <Building2 className="h-3.5 w-3.5 text-[#2563EB]" />
            Sede asignada
          </span>
          <p className="mt-1 text-xs font-bold text-[#0F294A]">{cita.sede.nombre}</p>
          <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-500">
            <MapPin className="h-3 w-3 shrink-0" />
            {cita.sede.direccion.municipio}, {cita.sede.direccion.estado}
          </p>
        </div>

        <div className="rounded-xl bg-slate-50 p-3.5">
          <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
            <Calendar className="h-3.5 w-3.5 text-[#2563EB]" />
            Fecha
          </span>
          <p className="mt-1 font-mono text-sm font-bold text-[#0F294A]">{cita.fecha}</p>
        </div>

        <div className="rounded-xl bg-slate-50 p-3.5">
          <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
            <Clock className="h-3.5 w-3.5 text-[#2563EB]" />
            Bloque horario
          </span>
          <p className="mt-1 font-mono text-sm font-bold text-[#0F294A]">{cita.bloque_horario}</p>
        </div>
      </div>

      <p className="mt-4 rounded-xl bg-blue-50/70 px-3.5 py-2.5 text-xs text-[#0F294A]">
        Presenta tu <strong>Comprobante QR</strong> (pestaña «Comprobante QR») junto a tus documentos originales al acudir a la sede.
      </p>
    </section>
  );
}
