"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";
import { Check, ChevronDown, Search } from "lucide-react";

export interface CustomSelectOption {
  value: string;
  label: string;
  sublabel?: string;
}

interface CustomSelectProps {
  options: CustomSelectOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  searchable?: boolean;
  compact?: boolean;
  highlighted?: boolean;
  ariaLabel?: string;
  className?: string;
}

export function CustomSelect({
  options,
  value,
  onChange,
  placeholder = "Seleccionar...",
  disabled = false,
  searchable = false,
  compact = false,
  highlighted = false,
  ariaLabel,
  className = "",
}: CustomSelectProps) {
  const [abierto, setAbierto] = useState(false);
  const [filtro, setFiltro] = useState("");
  const [indiceActivo, setIndiceActivo] = useState(0);
  const contenedorRef = useRef<HTMLDivElement | null>(null);
  const inputBusquedaRef = useRef<HTMLInputElement | null>(null);
  const listboxId = useId();

  const opcionSeleccionada = useMemo(
    () => options.find((o) => o.value === value) || null,
    [options, value]
  );

  const opcionesFiltradas = useMemo(() => {
    const q = filtro.trim().toLowerCase();
    if (!q) return options;
    return options.filter(
      (o) =>
        o.label.toLowerCase().includes(q) ||
        (o.sublabel && o.sublabel.toLowerCase().includes(q))
    );
  }, [options, filtro]);

  useEffect(() => {
    if (!abierto) return;

    const handleClickFuera = (e: MouseEvent) => {
      if (contenedorRef.current && !contenedorRef.current.contains(e.target as Node)) {
        setAbierto(false);
        setFiltro("");
      }
    };

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setAbierto(false);
        setFiltro("");
      }
    };

    document.addEventListener("mousedown", handleClickFuera);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleClickFuera);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [abierto]);

  useEffect(() => {
    if (abierto && searchable) {
      setTimeout(() => inputBusquedaRef.current?.focus(), 30);
    }
    if (abierto) {
      const idx = opcionesFiltradas.findIndex((o) => o.value === value);
      setIndiceActivo(idx >= 0 ? idx : 0);
    }
  }, [abierto, searchable, value, opcionesFiltradas]);

  const handleSeleccionar = (val: string) => {
    onChange(val);
    setAbierto(false);
    setFiltro("");
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (disabled) return;
    if (!abierto && (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      setAbierto(true);
      return;
    }
    if (!abierto) return;

    if (e.key === "ArrowDown") {
      e.preventDefault();
      setIndiceActivo((prev) => Math.min(prev + 1, Math.max(opcionesFiltradas.length - 1, 0)));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setIndiceActivo((prev) => Math.max(prev - 1, 0));
    } else if (e.key === "Enter") {
      e.preventDefault();
      const target = opcionesFiltradas[indiceActivo];
      if (target) handleSeleccionar(target.value);
    }
  };

  return (
    <div ref={contenedorRef} className={`relative ${className}`} onKeyDown={handleKeyDown}>
      <button
        type="button"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={abierto}
        aria-controls={listboxId}
        aria-label={ariaLabel || placeholder}
        onClick={() => !disabled && setAbierto((v) => !v)}
        className={`flex w-full items-center justify-between gap-2 rounded-xl border text-left transition-all duration-150 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/15 ${
          compact ? "h-9 px-3 text-xs" : "h-12 px-3.5 text-[15px]"
        } ${
          disabled
            ? "cursor-not-allowed border-slate-200/70 bg-slate-100/70 text-slate-400 opacity-75"
            : abierto
              ? "cursor-pointer border-[#2563EB] bg-white text-[#0F294A] shadow-xs ring-4 ring-blue-500/15"
              : highlighted
                ? "cursor-pointer border-[#2563EB]/70 bg-blue-50/40 text-[#0F294A] shadow-xs ring-4 ring-blue-500/12 hover:border-[#2563EB] hover:bg-white"
                : "cursor-pointer border-slate-200 bg-slate-50/80 text-slate-900 hover:border-[#2563EB]/45 hover:bg-white"
        }`}
      >
        <span className={`truncate ${opcionSeleccionada ? "font-medium text-[#0F294A]" : highlighted ? "font-medium text-[#2563EB]" : "text-slate-400"}`}>
          {opcionSeleccionada ? opcionSeleccionada.label : placeholder}
        </span>
        <ChevronDown
          aria-hidden="true"
          className={`h-4 w-4 shrink-0 transition-transform duration-200 ${
            highlighted && !disabled ? "text-[#2563EB]" : "text-slate-400"
          } ${
            abierto ? "rotate-180 text-[#2563EB]" : ""
          }`}
        />
      </button>

      {abierto && (
        <div
          id={listboxId}
          role="listbox"
          className="animate-modal-enter absolute left-0 right-0 z-50 mt-1.5 min-w-[160px] overflow-hidden rounded-2xl border border-slate-200/90 bg-white p-1.5 shadow-xl shadow-slate-900/10"
        >
          {searchable && options.length > 5 && (
            <div className="relative mb-1.5 border-b border-slate-100 pb-1.5">
              <Search
                aria-hidden="true"
                className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400"
              />
              <input
                ref={inputBusquedaRef}
                type="text"
                value={filtro}
                onChange={(e) => {
                  setFiltro(e.target.value);
                  setIndiceActivo(0);
                }}
                placeholder="Buscar..."
                className="w-full rounded-lg bg-slate-50 py-1.5 pl-8 pr-2.5 text-xs text-slate-900 placeholder:text-slate-400 outline-none focus:bg-white focus:ring-2 focus:ring-blue-500/20"
              />
            </div>
          )}

          <div className="max-h-52 overflow-y-auto overscroll-contain">
            {opcionesFiltradas.length === 0 ? (
              <p className="px-3 py-2.5 text-center text-xs text-slate-400">Sin coincidencias</p>
            ) : (
              opcionesFiltradas.map((opt, idx) => {
                const seleccionado = opt.value === value;
                const enfocado = idx === indiceActivo;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    role="option"
                    aria-selected={seleccionado}
                    onMouseEnter={() => setIndiceActivo(idx)}
                    onClick={() => handleSeleccionar(opt.value)}
                    className={`flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left transition ${
                      compact ? "text-xs" : "text-sm"
                    } ${
                      seleccionado
                        ? "bg-blue-50 font-semibold text-[#2563EB]"
                        : enfocado
                          ? "bg-slate-100/80 text-[#0F294A]"
                          : "text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block truncate">{opt.label}</span>
                      {opt.sublabel && (
                        <span className="block truncate text-[11px] font-normal text-slate-400">
                          {opt.sublabel}
                        </span>
                      )}
                    </span>
                    {seleccionado && <Check className="h-3.5 w-3.5 shrink-0 text-[#2563EB]" />}
                  </button>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
