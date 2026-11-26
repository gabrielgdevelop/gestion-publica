"use client";

import { ArrowRight, Building2 } from "lucide-react";
import type { TramiteResumen } from "../types/catalogo.types";

interface BuscadorSugerenciasDropdownProps {
  busqueda: string;
  resultados: TramiteResumen[];
  indiceActivo: number;
  onIndiceChange: (idx: number) => void;
  onSeleccionar: (slug: string) => void;
}

export function BuscadorSugerenciasDropdown({
  busqueda,
  resultados,
  indiceActivo,
  onIndiceChange,
  onSeleccionar,
}: BuscadorSugerenciasDropdownProps) {
  return (
    <div
      role="listbox"
      aria-label="Trámites sugeridos"
      className="animate-step-enter absolute left-0 right-0 top-full z-30 mt-2 overflow-hidden rounded-3xl border border-slate-200/90 bg-white p-2 text-left shadow-xl shadow-blue-950/10"
    >
      {resultados.length > 0 ? (
        <>
          {resultados.map((item, idx) => {
            const seleccionado = idx === indiceActivo;
            return (
              <button
                key={item.id}
                type="button"
                role="option"
                aria-selected={seleccionado}
                onMouseEnter={() => onIndiceChange(idx)}
                onMouseDown={(e) => {
                  e.preventDefault();
                  onSeleccionar(item.slug);
                }}
                className={`flex w-full items-center justify-between gap-3 rounded-2xl px-3.5 py-2.5 text-left transition ${
                  seleccionado
                    ? "bg-[#2563EB]/8 text-[#0F294A]"
                    : "text-slate-700 hover:bg-slate-50"
                }`}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-[#0F294A]">
                      <Building2 className="h-3 w-3 text-[#2563EB]" />
                      {item.institucion.siglas}
                    </span>
                    <span className="truncate text-sm font-semibold text-[#0F294A]">
                      {item.titulo}
                    </span>
                  </div>
                  <p className="mt-0.5 truncate text-xs text-slate-500">
                    {item.descripcionCorta}
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 shrink-0 text-[#2563EB]" />
              </button>
            );
          })}
          <p className="border-t border-slate-100 px-3.5 pb-1 pt-2 text-[11px] text-slate-400">
            Presiona <strong className="text-slate-600">Enter</strong> para ir directo al trámite seleccionado
          </p>
        </>
      ) : (
        <p className="px-4 py-3 text-xs text-slate-500">
          No encontramos un trámite para «<strong className="text-[#0F294A]">{busqueda}</strong>». Prueba con cédula, extravío, pasaporte, RIF, solvencia o título.
        </p>
      )}
    </div>
  );
}
