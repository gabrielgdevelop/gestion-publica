"use client";

import Link from "next/link";
import { AlertTriangle, Archive, ArrowRight, BellRing, CalendarClock } from "lucide-react";

export interface AlertaVencimientoItem {
  id: number;
  documento_uuid: string;
  tipo_recaudo__codigo: string;
  tipo_recaudo__nombre: string;
  institucion_emisora__siglas: string | null;
  nombre_original: string;
  sha256_hash: string;
  fecha_emision: string | null;
  fecha_vencimiento: string | null;
  notificado_por_vencer: boolean;
  tramite_renovacion_slug: string | null;
  estado_vigencia: "SIN_VENCIMIENTO" | "VIGENTE" | "POR_VENCER" | "VENCIDO" | string;
  dias_restantes: number | null;
  requiere_alerta: boolean;
  nivel_alerta: "none" | "warning" | "urgent" | "expired" | string;
  mensaje_alerta: string;
}

export interface ResumenAlertasVencimiento {
  dias_anticipacion: number;
  total_alertas: number;
  por_vencer_count: number;
  vencidos_count: number;
  correos_despachados_ahora: number;
  alertas: AlertaVencimientoItem[];
}

interface AlertaVencimientosBannerProps {
  resumen: ResumenAlertasVencimiento | null;
  onIrABoveda?: () => void;
}

function formatearFechaCortaIso(iso: string | null): string {
  if (!iso) return "";
  const partes = iso.split("-");
  if (partes.length !== 3) return iso;
  return `${partes[2]}/${partes[1]}/${partes[0]}`;
}

function etiquetaDias(item: AlertaVencimientoItem): string {
  if (item.estado_vigencia === "VENCIDO") return "Vencido";
  if (item.dias_restantes === 0) return "Vence hoy";
  if (item.dias_restantes === 1) return "Vence mañana";
  if (typeof item.dias_restantes === "number") return `Vence en ${item.dias_restantes} días`;
  return "Próximo a vencer";
}

export function AlertaVencimientosBanner({
  resumen,
  onIrABoveda,
}: AlertaVencimientosBannerProps) {
  if (!resumen || resumen.total_alertas === 0) return null;

  const tieneVencidos = resumen.vencidos_count > 0;
  const titulo = tieneVencidos
    ? resumen.total_alertas === 1
      ? "Tienes 1 documento vencido en tu Bóveda Digital"
      : `Tienes ${resumen.total_alertas} documentos vencidos o por vencer`
    : resumen.total_alertas === 1
      ? "Tienes 1 documento próximo a vencer"
      : `Tienes ${resumen.total_alertas} documentos próximos a vencer`;

  return (
    <section
      role="status"
      aria-live="polite"
      className={`rounded-3xl border p-5 shadow-xs ${
        tieneVencidos
          ? "border-rose-200 bg-rose-50/80 text-rose-950"
          : "border-amber-200 bg-amber-50/85 text-amber-950"
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl ${
              tieneVencidos
                ? "bg-rose-100 text-rose-700"
                : "bg-amber-100 text-amber-700"
            }`}
          >
            {tieneVencidos ? (
              <AlertTriangle className="h-5 w-5" />
            ) : (
              <BellRing className="h-5 w-5" />
            )}
          </div>
          <div>
            <h2 className="text-sm font-bold sm:text-base">{titulo}</h2>
            <p className="mt-0.5 text-xs opacity-85">
              Te avisamos con {resumen.dias_anticipacion} días de anticipación para que renueves tus documentos sin contratiempos. También enviamos un recordatorio a tu correo electrónico.
            </p>
          </div>
        </div>

        {onIrABoveda && (
          <button
            type="button"
            onClick={onIrABoveda}
            className="inline-flex items-center gap-1.5 rounded-full border border-current/20 bg-white/85 px-3.5 py-1.5 text-xs font-semibold text-[#0F294A] transition hover:bg-white"
          >
            <Archive className="h-3.5 w-3.5" />
            Ver Mi Bóveda
          </button>
        )}
      </div>

      <div className="mt-4 grid gap-2.5 sm:grid-cols-2">
        {resumen.alertas.map((item) => {
          const esVencido = item.estado_vigencia === "VENCIDO";
          return (
            <div
              key={item.id}
              className="flex flex-col justify-between gap-3 rounded-2xl border border-white/80 bg-white/95 p-3.5 text-slate-800 shadow-2xs"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    {item.institucion_emisora__siglas && (
                      <span className="font-mono text-[10px] font-bold uppercase text-slate-500">
                        {item.institucion_emisora__siglas}
                      </span>
                    )}
                    <p className="truncate text-sm font-bold text-[#0F294A]">
                      {item.tipo_recaudo__nombre}
                    </p>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                      esVencido
                        ? "bg-rose-100 text-rose-700"
                        : item.nivel_alerta === "urgent"
                          ? "bg-orange-100 text-orange-800"
                          : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {etiquetaDias(item)}
                  </span>
                </div>

                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {item.mensaje_alerta}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500">
                  <CalendarClock className="h-3.5 w-3.5" />
                  Vencimiento: <strong>{formatearFechaCortaIso(item.fecha_vencimiento)}</strong>
                </span>

                {item.tramite_renovacion_slug && (
                  <Link
                    href={`/tramites/${item.tramite_renovacion_slug}`}
                    className="inline-flex items-center gap-1 rounded-full bg-[#0F294A] px-3 py-1 text-[11px] font-semibold text-white transition hover:bg-[#2563EB]"
                  >
                    Renovar ahora
                    <ArrowRight className="h-3 w-3" />
                  </Link>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
