"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, Eye, RefreshCw, ShieldAlert } from "lucide-react";
import { apiAuthFetch } from "@/core/api/apiClient";

interface AlertaItem {
  id: number;
  tipo: string;
  severidad: string;
  institucion: string | null;
  expediente_codigo: string | null;
  resumen: string;
  detalle: Record<string, unknown>;
  creado_en: string;
}

interface AuditoriaItem {
  id: string;
  accion: string;
  entidad: string;
  entidad_id: string;
  detalle: Record<string, unknown>;
  creado_en: string;
}

export default function InvestigacionesPage() {
  const [alertas, setAlertas] = useState<AlertaItem[]>([]);
  const [auditoria, setAuditoria] = useState<AuditoriaItem[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const cargarDatos = async () => {
    setCargando(true);
    setError(null);
    try {
      const [resAlertas, resAudit] = await Promise.all([
        apiAuthFetch<{ alertas: AlertaItem[] }>("/tramites/investigaciones/alertas/"),
        apiAuthFetch<{ auditoria: AuditoriaItem[] }>("/tramites/investigaciones/auditoria/"),
      ]);
      setAlertas(resAlertas.alertas || []);
      setAuditoria(resAudit.auditoria || []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Acceso restringido a Inspectoría de Investigaciones o Ministro Master."
      );
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    let activo = true;
    Promise.all([
      apiAuthFetch<{ alertas: AlertaItem[] }>("/tramites/investigaciones/alertas/"),
      apiAuthFetch<{ auditoria: AuditoriaItem[] }>("/tramites/investigaciones/auditoria/"),
    ])
      .then(([resAlertas, resAudit]) => {
        if (!activo) return;
        setAlertas(resAlertas.alertas || []);
        setAuditoria(resAudit.auditoria || []);
      })
      .catch((err) => {
        if (!activo) return;
        setError(
          err instanceof Error
            ? err.message
            : "Acceso restringido a Inspectoría de Investigaciones o Ministro Master."
        );
      })
      .finally(() => {
        if (activo) setCargando(false);
      });
    return () => {
      activo = false;
    };
  }, []);

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-5">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-[#0F294A]">
            <Eye className="h-3.5 w-3.5 text-[#1D4ED8]" />
            MODO SOLO LECTURA · AUDITORÍA INMUTABLE
          </span>
          <h1 className="mt-2 text-2xl font-bold text-[#0F294A]">
            Dirección de Investigaciones y Control Anticorrupción
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Supervisión en tiempo real de bloqueos de Pago Móvil, accesos cross-institución y autogestiones presidenciales auditadas.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void cargarDatos()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Actualizar
        </button>
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm font-medium text-rose-700">
          {error}
        </div>
      )}

      {cargando ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Cargando registros de auditoría inmutable...
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
              <ShieldAlert className="h-5 w-5 text-rose-600" />
              Alertas Anticorrupción ({alertas.length})
            </h2>
            <div className="mt-4 space-y-3">
              {alertas.length === 0 ? (
                <p className="text-xs text-slate-500">Sin alertas registradas para tu jurisdicción.</p>
              ) : (
                alertas.map((a) => (
                  <div key={a.id} className="status-card-rose rounded-lg border border-slate-200 p-3.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[11px] font-bold text-rose-700">{a.tipo}</span>
                      <span className="rounded bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-800">
                        {a.severidad}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs font-semibold text-[#0F294A]">{a.resumen}</p>
                    <div className="mt-2 flex flex-wrap gap-3 font-mono text-[11px] text-slate-500">
                      {a.institucion && <span>Ente: {a.institucion}</span>}
                      {a.expediente_codigo && <span>Exp: {a.expediente_codigo}</span>}
                    </div>
                  </div>
                ))
              )}
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-[#0F294A]">
              <AlertTriangle className="h-5 w-5 text-amber-600" />
              Bitácora Append-Only ({auditoria.length})
            </h2>
            <div className="mt-4 max-h-[520px] space-y-2.5 overflow-y-auto pr-1">
              {auditoria.length === 0 ? (
                <p className="text-xs text-slate-500">Sin eventos de auditoría registrados.</p>
              ) : (
                auditoria.map((log) => (
                  <div key={log.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-[#0F294A]">{log.accion}</span>
                      <span className="text-[10px] text-slate-500">{log.entidad} #{log.entidad_id}</span>
                    </div>
                    <pre className="mt-1.5 overflow-x-auto whitespace-pre-wrap font-mono text-[10px] text-slate-600">
                      {JSON.stringify(log.detalle)}
                    </pre>
                  </div>
                ))
              )}
            </div>
          </section>
        </div>
      )}
    </main>
  );
}
