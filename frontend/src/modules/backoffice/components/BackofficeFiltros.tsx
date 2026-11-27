"use client";

import { Search } from "lucide-react";
import { CustomSelect } from "@/core/ui/CustomSelect";
import type { TipoEntidadCatalogo } from "../types/backoffice.types";

const ESTADOS_FILTRO: { value: string; label: string }[] = [
  { value: "BORRADOR", label: "Borrador" },
  { value: "EN_REVISION_DOCS", label: "En Revisión Documental" },
  { value: "OBSERVADA", label: "Observada / Subsanación" },
  { value: "PREVALIDADA_QR", label: "Pre-validada con QR" },
  { value: "CITA_AGENDADA", label: "Cita Agendada" },
  { value: "EN_TAQUILLA", label: "En Taquilla Presencial" },
  { value: "APROBADO", label: "Aprobado" },
  { value: "RECHAZADA", label: "Rechazado" },
  { value: "FINALIZADA", label: "Finalizado" },
];

interface BackofficeFiltrosProps {
  busqueda: string;
  filtroEstado: string;
  filtroTipoEntidad: string;
  esAdminGlobal: boolean;
  tiposEntidad: TipoEntidadCatalogo[];
  onBusquedaChange: (value: string) => void;
  onEstadoChange: (value: string) => void;
  onTipoEntidadChange: (value: string) => void;
  onBuscar: () => void;
}

export function BackofficeFiltros({
  busqueda,
  filtroEstado,
  filtroTipoEntidad,
  esAdminGlobal,
  tiposEntidad,
  onBusquedaChange,
  onEstadoChange,
  onTipoEntidadChange,
  onBuscar,
}: BackofficeFiltrosProps) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onBuscar();
      }}
      className="mt-5 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-12"
    >
      <div className="relative sm:col-span-5">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          type="text"
          value={busqueda}
          onChange={(e) => onBusquedaChange(e.target.value)}
          placeholder="Código expediente QR, cédula, RIF o nombre..."
          className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 outline-none focus:border-[#2563EB] focus:bg-white"
        />
      </div>

      <CustomSelect
        compact
        className="sm:col-span-3"
        ariaLabel="Filtrar por estado"
        value={filtroEstado}
        onChange={onEstadoChange}
        placeholder="Todos los estados"
        options={[
          { value: "", label: "Todos los estados" },
          ...ESTADOS_FILTRO,
        ]}
      />

      {esAdminGlobal && (
        <CustomSelect
          compact
          className="sm:col-span-2"
          ariaLabel="Filtrar por tipo de entidad"
          value={filtroTipoEntidad}
          onChange={onTipoEntidadChange}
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
  );
}
