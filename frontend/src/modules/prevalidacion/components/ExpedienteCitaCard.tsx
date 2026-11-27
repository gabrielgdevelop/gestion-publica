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
  const puedeAgendar = ["PREVALIDADA_QR", "PREVALIDADO_QR", "CITA_AGENDADA"].includes(
    solicitud.estado_actual.codigo
  );
  if (!solicitud.cita_taquilla && !puedeAgendar) return null;

  const hoyIso = new Date().toISOString().split("T")[0];
  const maxIso = "2027-12-31";

  const handleFechaInput = (raw: string) => {
    // Limita estrictamente el año a 4 dígitos (YYYY-MM-DD)
    const partes = raw.split("-");
    if (partes[0] && partes[0].length > 4) {
      partes[0] = partes[0].slice(0, 4);
    }
    onFechaChange(partes.join("-"));
  };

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
        <form onSubmit={onSubmit} className="mt-4 space-y-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Sede institucional
            </label>
            <CustomSelect
              searchable
              ariaLabel="Seleccionar sede"
              value={String(sedeId)}
              onChange={onSedeChange}
              placeholder="Selecciona una sede"
              options={sedes.map((s) => ({
                value: String(s.id),
                label: s.nombre,
                sublabel: `${s.direccion.municipio}, ${s.direccion.estado}`,
              }))}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="cita-fecha-input" className="mb-1 block text-xs font-semibold text-slate-600">
                Fecha de la cita
              </label>
              <input
                id="cita-fecha-input"
                type="date"
                required
                min={hoyIso}
                max={maxIso}
                value={fechaCita}
                onChange={(e) => handleFechaInput(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50/80 px-3.5 py-2.5 text-sm text-slate-900 outline-none transition focus:border-[#2563EB] focus:bg-white focus:ring-4 focus:ring-blue-500/10"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Bloque horario
              </label>
              <CustomSelect
                ariaLabel="Bloque horario"
                value={bloqueHorario}
                onChange={onBloqueChange}
                placeholder="Horario"
                options={BLOQUES_HORARIOS.map((b) => ({ value: b, label: b }))}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={agendando}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#0F294A] px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#163A66] disabled:opacity-50"
          >
            {agendando && <Loader2 className="h-4 w-4 animate-spin" />}
            {solicitud.cita_taquilla ? "Reprogramar cita en sede" : "Confirmar cita presencial"}
          </button>
        </form>
      )}
    </section>
  );
}
