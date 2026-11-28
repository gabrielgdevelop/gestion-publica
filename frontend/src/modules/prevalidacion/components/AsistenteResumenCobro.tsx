"use client";

import { useEffect, useState } from "react";
import { Receipt } from "lucide-react";
import { apiFetch } from "@/core/api/apiClient";
import type { ConceptoPago } from "@/modules/motor-reglas/types/reglas.types";

interface AsistenteResumenCobroProps {
  conceptos: ConceptoPago[];
  costoBaseTexto: string;
}

function formatearMonto(valor: number): string {
  return valor.toLocaleString("es-VE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export function AsistenteResumenCobro({
  conceptos,
  costoBaseTexto,
}: AsistenteResumenCobroProps) {
  const [tasaBcv, setTasaBcv] = useState<number>(924.35);

  useEffect(() => {
    let activo = true;
    apiFetch<{ tasa_bcv_oficial: string }>("/pagos/bancos/")
      .then((res) => {
        if (!activo) return;
        const parsed = Number.parseFloat(res.tasa_bcv_oficial);
        if (!Number.isNaN(parsed) && parsed > 0) setTasaBcv(parsed);
      })
      .catch(() => {});
    return () => {
      activo = false;
    };
  }, []);

  const totalesPorMoneda = conceptos.reduce<Record<string, number>>((acc, item) => {
    const montoNum = Number.parseFloat(item.monto);
    if (Number.isNaN(montoNum)) return acc;
    const moneda = item.moneda || "USD";
    acc[moneda] = (acc[moneda] || 0) + (item.es_exoneracion ? 0 : montoNum);
    return acc;
  }, {});

  const monedas = Object.entries(totalesPorMoneda);
  const totalUsd = totalesPorMoneda["USD"] || 0;
  const totalBs = totalUsd * tasaBcv;
  const esGratuito =
    conceptos.length > 0 && monedas.every(([, total]) => total <= 0);

  return (
    <section className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-7">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#2563EB]/10 text-[#2563EB]">
            <Receipt className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#0F294A]">Resumen de cobro y aranceles</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Conversión oficial a Bolívares según Tasa BCV del día:{" "}
              <strong className="font-mono text-[#0F294A]">Bs. {formatearMonto(tasaBcv)} / USD</strong>
            </p>
          </div>
        </div>

        {esGratuito && (
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">
            Trámite exonerado
          </span>
        )}
      </div>

      {conceptos.length > 0 ? (
        <div className="mt-5 overflow-hidden rounded-2xl border border-slate-100 bg-[#F8FAFC]">
          <div className="divide-y divide-slate-200/70">
            {conceptos.map((c) => {
              const montoNum = Number.parseFloat(c.monto);
              const textoMonto = Number.isNaN(montoNum)
                ? `${c.monto} ${c.moneda}`
                : `${formatearMonto(montoNum)} ${c.moneda}`;
              return (
                <div
                  key={c.id}
                  className="flex items-center justify-between gap-4 px-4 py-3.5 text-sm"
                >
                  <span className="min-w-0 text-slate-700">{c.nombre}</span>
                  <div className="shrink-0 text-right">
                    <span
                      className={`block whitespace-nowrap font-mono text-sm font-semibold tabular-nums ${
                        c.es_exoneracion ? "text-emerald-600" : "text-[#0F294A]"
                      }`}
                    >
                      {c.es_exoneracion ? "Exonerado" : textoMonto}
                    </span>
                    {!c.es_exoneracion && c.moneda === "USD" && montoNum > 0 && (
                      <span className="block font-mono text-[11px] text-slate-500">
                        Bs. {formatearMonto(montoNum * tasaBcv)}
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {monedas.length > 0 && (
            <div className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-200 bg-white px-4 py-3.5">
              <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
                Total estimado (BCV)
              </span>
              <div className="flex flex-wrap items-center justify-end gap-3">
                {esGratuito ? (
                  <span className="whitespace-nowrap font-mono text-base font-bold text-emerald-600">
                    Bs. 0,00
                  </span>
                ) : (
                  <>
                    {monedas.map(([moneda, total]) => (
                      <span
                        key={moneda}
                        className="whitespace-nowrap font-mono text-base font-bold tabular-nums text-[#0F294A]"
                      >
                        {formatearMonto(total)} {moneda}
                      </span>
                    ))}
                    {totalUsd > 0 && (
                      <span className="rounded-lg bg-blue-50 px-2.5 py-1 font-mono text-sm font-bold text-[#1D4ED8]">
                        Bs. {formatearMonto(totalBs)}
                      </span>
                    )}
                  </>
                )}
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="mt-4 rounded-2xl bg-[#F8FAFC] px-4 py-3.5 text-sm text-slate-600">
          Costo referencial: <strong className="text-[#0F294A]">{costoBaseTexto}</strong>
        </div>
      )}
    </section>
  );
}
