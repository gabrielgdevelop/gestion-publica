"use client";

import { Calendar, Loader2 } from "lucide-react";
import { CustomSelect } from "@/core/ui/CustomSelect";
import type { SedeInstitucion } from "@/modules/motor-reglas/types/reglas.types";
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
  sedes: SedeInstitucion[];
  sedeId: string;
  fechaCita: string;
  bloqueHorario: string;
  agendando: boolean;
  onSedeChange: (value: string) => void;
  onFechaChange: (value: string) => void;
  onBloqueChange: (value: string) => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function ExpedienteCitaCard({
  solicitud,
  sedes,
  sedeId,
  fechaCita,
  bloqueHorario,
  agendando,
  onSedeChange,
  onFechaChange,
  onBloqueChange,
  onSubmit,
}: ExpedienteCitaCardProps) {
  const puedeAgendar = ["PREVALIDADA_QR", "CITA_AGENDADA"].includes(
    solicitud.estado_actual.codigo
  );
  if (!solicitud.cita_taquilla && !puedeAgendar) return null;

  return (
    <section className="rounded-2xl border border-blue-200 bg-white p-5 shadow-xs">
      <div className="flex items-center gap-2">
        <Calendar className="h-4 w-4 text-[#2563EB]" />
        <h2 className="text-sm font-bold text-[#0F294A]">Cita presencial en taquilla</h2>
      </div>

      {solicitud.cita_taquilla && (
        <div className="mt-3 rounded-xl bg-blue-50/70 p-3.5 text-xs text-[#0F294A]">
          <p className="font-bold">{solicitud.cita_taquilla.sede.nombre}</p>
          <p className="mt-0.5 text-slate-600">
            Fecha: <strong>{solicitud.cita_taquilla.fecha}</strong> · Bloque:{" "}
            <strong>{solicitud.cita_taquilla.bloque_horario}</strong> · Estatus:{" "}
            <strong>{solicitud.cita_taquilla.estado_cita}</strong>
          </p>
        </div>
      )}

      {puedeAgendar && sedes.length > 0 && (
        <form onSubmit={onSubmit} className="mt-4 grid gap-2.5 sm:grid-cols-4">
          <CustomSelect
            compact
            searchable
            className="sm:col-span-2"
            ariaLabel="Seleccionar sede"
            value={sedeId}
            onChange={onSedeChange}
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
            onChange={(e) => onFechaChange(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2 text-xs text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
          />
          <CustomSelect
            compact
            ariaLabel="Bloque horario"
            value={bloqueHorario}
            onChange={onBloqueChange}
            placeholder="Horario"
            options={BLOQUES_HORARIOS.map((b) => ({ value: b, label: b }))}
          />
          <button
            type="submit"
            disabled={agendando}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50 sm:col-span-4"
          >
            {agendando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {solicitud.cita_taquilla ? "Reprogramar cita en sede" : "Confirmar cita presencial"}
          </button>
        </form>
      )}
    </section>
  );
}
