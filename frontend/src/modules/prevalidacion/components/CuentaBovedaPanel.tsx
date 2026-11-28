"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Archive,
  ArrowRight,
  BellRing,
  Calendar,
  CheckCircle2,
  FileCheck2,
  Landmark,
  Loader2,
  Scale,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { apiAuthFetch } from "@/core/api/apiClient";
import {
  AlertaVencimientosBanner,
  type AlertaVencimientoItem,
  type ResumenAlertasVencimiento,
} from "./AlertaVencimientosBanner";

type ActivoBoveda = AlertaVencimientoItem;

interface HitoJuridico {
  codigo: string;
  titulo: string;
  ente: string;
  etapa_edad?: string;
  estado: "VIGENTE" | "ACTIVO" | "EN_TRAMITE" | "SUGERIDO" | "PENDIENTE" | "POR_RESGUARDAR" | string;
  detalle: string;
  tramite_slug?: string | null;
  expediente_id?: string | null;
}

interface HistorialJuridico {
  perfil_completo: boolean;
  tipo_persona: string;
  edad: number | null;
  fecha_nacimiento: string | null;
  sexo: string | null;
  rango_edad_legal: string;
  es_adulto_mayor: boolean;
  rif: string | null;
  rif_sugerido: string | null;
  hitos_esenciales: HitoJuridico[];
  registros_opcionales: HitoJuridico[];
}

const BADGE_HITO: Record<string, { texto: string; clase: string }> = {
  VIGENTE: { texto: "Vigente", clase: "bg-emerald-50 text-emerald-700" },
  ACTIVO: { texto: "Activo", clase: "bg-blue-50 text-[#1D4ED8]" },
  EN_TRAMITE: { texto: "En trámite", clase: "bg-sky-50 text-sky-700" },
  SUGERIDO: { texto: "Recomendado", clase: "bg-amber-50 text-amber-800" },
  POR_RESGUARDAR: { texto: "Por resguardar", clase: "bg-slate-100 text-slate-600" },
  PENDIENTE: { texto: "Pendiente", clase: "bg-amber-50 text-amber-800" },
};

export function CuentaBovedaPanel() {
  const [activos, setActivos] = useState<ActivoBoveda[]>([]);
  const [alertasVencimiento, setAlertasVencimiento] =
    useState<ResumenAlertasVencimiento | null>(null);
  const [historial, setHistorial] = useState<HistorialJuridico | null>(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    let activo = true;
    apiAuthFetch<{
      activos: ActivoBoveda[];
      alertas_vencimiento?: ResumenAlertasVencimiento | null;
      historial_juridico?: HistorialJuridico | null;
    }>("/tramites/boveda/")
      .then((res) => {
        if (!activo) return;
        setActivos(res.activos || []);
        setAlertasVencimiento(res.alertas_vencimiento || null);
        setHistorial(res.historial_juridico || null);
      })
      .catch(() => {})
      .finally(() => {
        if (activo) setCargando(false);
      });
    return () => {
      activo = false;
    };
  }, []);

  return (
    <div className="animate-step-enter space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#0F294A]">
          Historial Jurídico y Bóveda Digital
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Resumen legal adaptado a tu edad en Venezuela y documentos verificados que se reutilizan automáticamente sin volver a subirlos.
        </p>
      </div>

      {cargando ? (
        <div className="flex items-center justify-center gap-2 rounded-3xl border border-slate-200 bg-white py-14 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin text-[#0F294A]" />
          Consultando tu historial jurídico y bóveda...
        </div>
      ) : (
        <>
          {/* 0. Alertas proactivas de documentos próximos a vencer (30 días) o vencidos */}
          <AlertaVencimientosBanner resumen={alertasVencimiento} />

          {/* 1. Historial Jurídico Estratégico por Edad (Venezuela) */}
          {historial && (
            <section className="space-y-4 rounded-3xl border border-slate-200/80 bg-white p-5 shadow-xs sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
                    <Scale className="h-5 w-5" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-[#0F294A]">
                      Tu Historial Jurídico Ciudadano
                    </h2>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {historial.edad !== null
                        ? `${historial.edad} años · Rango legal ${historial.rango_edad_legal}${historial.es_adulto_mayor ? " · Prioridad Adulto Mayor" : ""}`
                        : "Completa tu fecha de nacimiento y sexo en Información personal para activar reglas exactas por edad."}
                    </p>
                  </div>
                </div>

                {!historial.perfil_completo && (
                  <Link
                    href="/mi-panel?seccion=perfil"
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#0F294A] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-[#163A66]"
                  >
                    Completar datos de perfil
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                )}
              </div>

              {/* Hitos esenciales universales según edad */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wide text-slate-400">
                  Documentos esenciales en Venezuela según tu edad
                </h3>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  {historial.hitos_esenciales.map((hito) => {
                    const badge = BADGE_HITO[hito.estado] || BADGE_HITO.PENDIENTE;
                    return (
                      <article
                        key={hito.codigo}
                        className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4"
                      >
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <span className="inline-flex items-center gap-1 rounded bg-white px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-600 ring-1 ring-slate-200">
                                <Landmark className="h-3 w-3 text-[#2563EB]" />
                                {hito.ente}
                              </span>
                              <p className="mt-1.5 text-sm font-bold text-[#0F294A]">
                                {hito.titulo}
                              </p>
                            </div>
                            <span
                              className={`shrink-0 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${badge.clase}`}
                            >
                              {badge.texto}
                            </span>
                          </div>
                          {hito.etapa_edad && (
                            <p className="mt-1 text-[11px] font-medium text-slate-400">
                              {hito.etapa_edad}
                            </p>
                          )}
                          <p className="mt-2 text-xs leading-relaxed text-slate-600">
                            {hito.detalle}
                          </p>
                        </div>

                        {hito.tramite_slug && hito.estado !== "VIGENTE" && (
                          <Link
                            href={`/tramites/${hito.tramite_slug}`}
                            className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[#2563EB] hover:underline"
                          >
                            Gestionar trámite
                            <ArrowRight className="h-3.5 w-3.5" />
                          </Link>
                        )}
                      </article>
                    );
                  })}
                </div>
              </div>

              {/* Registros opcionales: SOLO los que el usuario realmente registró/solicitó */}
              <div className="border-t border-slate-100 pt-4">
                <div className="flex items-center gap-1.5">
                  <Sparkles className="h-3.5 w-3.5 text-teal-600" />
                  <h3 className="text-xs font-bold uppercase tracking-wide text-slate-400">
                    Registros opcionales vinculados a ti
                  </h3>
                </div>
                {historial.registros_opcionales.length === 0 ? (
                  <p className="mt-2 rounded-xl bg-slate-50 px-3.5 py-3 text-xs text-slate-500">
                    Solo mostramos registros opcionales (INTT, Pasaporte, Títulos, Empresas o Vivienda) cuando los solicitas o registras. Si no tienes vehículo ni requieres pasaporte, no te pediremos trámites innecesarios.
                  </p>
                ) : (
                  <div className="mt-3 grid gap-3 sm:grid-cols-2">
                    {historial.registros_opcionales.map((reg) => {
                      const badge = BADGE_HITO[reg.estado] || BADGE_HITO.EN_TRAMITE;
                      return (
                        <article
                          key={reg.codigo}
                          className="rounded-2xl border border-slate-200 bg-white p-4"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <span className="font-mono text-[10px] font-bold text-slate-500">
                                {reg.ente}
                              </span>
                              <p className="text-sm font-bold text-[#0F294A]">{reg.titulo}</p>
                            </div>
                            <span
                              className={`shrink-0 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${badge.clase}`}
                            >
                              {badge.texto}
                            </span>
                          </div>
                          <p className="mt-1.5 text-xs text-slate-600">{reg.detalle}</p>
                        </article>
                      );
                    })}
                  </div>
                )}
              </div>
            </section>
          )}

          {/* 2. Archivos verificados en Bóveda Digital */}
          <section className="space-y-3">
            <h2 className="text-base font-bold text-[#0F294A]">
              Documentos resguardados en tu Bóveda ({activos.length})
            </h2>

            {activos.length === 0 ? (
              <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-10 text-center">
                <Archive className="mx-auto h-9 w-9 text-slate-300" />
                <p className="mt-3 text-sm font-bold text-[#0F294A]">
                  Aún no tienes documentos sellados en bóveda
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Cada documento que un funcionario apruebe en tus trámites se resguardará automáticamente aquí para que nunca tengas que volver a subirlo.
                </p>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {activos.map((item) => {
                  const esVencido = item.estado_vigencia === "VENCIDO";
                  const esPorVencer = item.estado_vigencia === "POR_VENCER";
                  const badgeClase = esVencido
                    ? "bg-rose-50 text-rose-700"
                    : esPorVencer
                      ? "bg-amber-50 text-amber-800"
                      : "bg-emerald-50 text-emerald-700";
                  const badgeTexto = esVencido
                    ? "Vencido"
                    : esPorVencer
                      ? item.dias_restantes === 0
                        ? "Vence hoy"
                        : item.dias_restantes === 1
                          ? "Vence mañana"
                          : `Vence en ${item.dias_restantes} días`
                      : "Vigente";

                  return (
                    <article
                      key={item.id}
                      className={`rounded-2xl border bg-white p-5 shadow-xs ${
                        esVencido
                          ? "border-rose-200"
                          : esPorVencer
                            ? "border-amber-200"
                            : "border-slate-200"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2.5">
                          <div
                            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
                              esVencido
                                ? "bg-rose-50 text-rose-700"
                                : esPorVencer
                                  ? "bg-amber-50 text-amber-700"
                                  : "bg-teal-50 text-teal-700"
                            }`}
                          >
                            {esVencido ? (
                              <AlertTriangle className="h-4 w-4" />
                            ) : esPorVencer ? (
                              <BellRing className="h-4 w-4" />
                            ) : (
                              <FileCheck2 className="h-4 w-4" />
                            )}
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-bold text-[#0F294A]">
                              {item.tipo_recaudo__nombre}
                            </p>
                            <p className="truncate text-xs text-slate-500">
                              {item.nombre_original || item.tipo_recaudo__codigo}
                            </p>
                          </div>
                        </div>
                        <span
                          className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${badgeClase}`}
                        >
                          {esVencido ? (
                            <AlertTriangle className="h-3 w-3" />
                          ) : esPorVencer ? (
                            <BellRing className="h-3 w-3" />
                          ) : (
                            <CheckCircle2 className="h-3 w-3" />
                          )}
                          {badgeTexto}
                        </span>
                      </div>

                      <div className="mt-4 space-y-1.5 rounded-xl bg-slate-50 p-3 text-[11px] text-slate-600">
                        {item.institucion_emisora__siglas && (
                          <p>
                            <span className="font-semibold text-slate-500">Ente emisor:</span>{" "}
                            <strong className="font-mono text-[#0F294A]">
                              {item.institucion_emisora__siglas}
                            </strong>
                          </p>
                        )}
                        <p className="flex items-center gap-1 font-mono text-[10px] text-slate-500">
                          <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-teal-600" />
                          Código de verificación: {item.sha256_hash.slice(0, 18).toUpperCase()}...
                        </p>
                        {item.fecha_vencimiento && (
                          <p
                            className={`flex items-center gap-1 ${
                              esVencido
                                ? "font-semibold text-rose-700"
                                : esPorVencer
                                  ? "font-semibold text-amber-800"
                                  : "text-slate-600"
                            }`}
                          >
                            <Calendar className="h-3.5 w-3.5 shrink-0" />
                            {esVencido ? "Venció el:" : "Vence el:"}{" "}
                            <strong>{item.fecha_vencimiento}</strong>
                          </p>
                        )}
                        {(esVencido || esPorVencer) && item.mensaje_alerta && (
                          <p
                            className={`pt-1 text-[11px] leading-relaxed ${
                              esVencido ? "text-rose-700" : "text-amber-800"
                            }`}
                          >
                            {item.mensaje_alerta}
                          </p>
                        )}
                      </div>

                      {(esVencido || esPorVencer) && item.tramite_renovacion_slug && (
                        <div className="mt-3 flex items-center justify-between gap-2">
                          <span className="text-[11px] text-slate-500">
                            {item.notificado_por_vencer
                              ? "Aviso enviado a tu correo"
                              : "Renovación recomendada"}
                          </span>
                          <Link
                            href={`/tramites/${item.tramite_renovacion_slug}`}
                            className="inline-flex items-center gap-1 rounded-full bg-[#0F294A] px-3 py-1.5 text-[11px] font-semibold text-white transition hover:bg-[#2563EB]"
                          >
                            Renovar ahora
                            <ArrowRight className="h-3 w-3" />
                          </Link>
                        </div>
                      )}
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
