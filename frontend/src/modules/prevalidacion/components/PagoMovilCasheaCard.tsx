"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  Check,
  CheckCircle2,
  Copy,
  CreditCard,
  ImageUp,
  Loader2,
  ShieldCheck,
} from "lucide-react";
import { apiAuthFetch, apiFetch } from "@/core/api/apiClient";
import { CustomSelect } from "@/core/ui/CustomSelect";

interface BancoSudeban {
  codigo: string;
  nombre: string;
}

interface DatosReceptor {
  banco_codigo: string;
  banco_nombre: string;
  rif_ente: string;
  cedula_receptor?: string;
  telefono_ente: string;
  telefono_formateado?: string;
}

interface OrdenPagoData {
  id: number;
  codigo_orden: string;
  monto_usd: string;
  tasa_bcv_congelada: string;
  monto_bs: string;
  estado: string;
  expira_en: string;
  datos_destino_ente: DatosReceptor;
}

interface PagoMovilCasheaCardProps {
  solicitudId: string;
  montoUsd: number;
  cedulaDefault?: string;
  telefonoDefault?: string;
  onConciliado?: () => void;
}

export function PagoMovilCasheaCard({
  solicitudId,
  montoUsd,
  cedulaDefault = "",
  telefonoDefault = "",
  onConciliado,
}: PagoMovilCasheaCardProps) {
  const [bancos, setBancos] = useState<BancoSudeban[]>([]);
  const [orden, setOrden] = useState<OrdenPagoData | null>(null);
  const [cargandoOrden, setCargandoOrden] = useState(true);
  const [copiadoCampo, setCopiadoCampo] = useState<string | null>(null);

  const [bancoEmisor, setBancoEmisor] = useState("0191");
  const [telefonoEmisor, setTelefonoEmisor] = useState(telefonoDefault || "04143387659");
  const [cedulaTitular, setCedulaTitular] = useState(cedulaDefault || "V-32235546");
  const [referencia, setReferencia] = useState("");
  const [fechaPago, setFechaPago] = useState(() => new Date().toISOString().split("T")[0]);
  const [montoReportado, setMontoReportado] = useState("");
  const [capturaArchivo, setCapturaArchivo] = useState<File | null>(null);

  const [enviando, setEnviando] = useState(false);
  const [conciliado, setConciliado] = useState(false);
  const [refConciliada, setRefConciliada] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let activo = true;
    Promise.all([
      apiFetch<{ bancos: BancoSudeban[] }>("/pagos/bancos/"),
      apiAuthFetch<OrdenPagoData>("/pagos/ordenes/", {
        method: "POST",
        body: JSON.stringify({
          solicitud_id: Number(solicitudId),
          monto_usd: montoUsd.toFixed(2),
        }),
      }),
    ])
      .then(([resBancos, resOrden]) => {
        if (!activo) return;
        setBancos(resBancos.bancos || []);
        setOrden(resOrden);
        setMontoReportado(resOrden.monto_bs);
        if (resOrden.estado === "CONCILIADA") {
          setConciliado(true);
        }
      })
      .catch((err: unknown) => {
        if (activo) {
          setError(err instanceof Error ? err.message : "No se pudo generar la orden de Pago Móvil.");
        }
      })
      .finally(() => {
        if (activo) setCargandoOrden(false);
      });
    return () => {
      activo = false;
    };
  }, [solicitudId, montoUsd]);

  if (montoUsd <= 0) return null;

  const copiarValor = async (campo: string, valor: string) => {
    try {
      await navigator.clipboard.writeText(valor);
      setCopiadoCampo(campo);
      setTimeout(() => setCopiadoCampo(null), 1500);
    } catch {
      // noop
    }
  };

  const handleReportarPago = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orden) return;
    if (!capturaArchivo) {
      setError("Debes subir la captura del comprobante de Pago Móvil para conciliar.");
      return;
    }

    setError(null);
    setEnviando(true);
    try {
      const formData = new FormData();
      formData.append("banco_emisor_codigo", bancoEmisor);
      formData.append("telefono_emisor", telefonoEmisor.trim());
      formData.append("cedula_titular", cedulaTitular.trim());
      formData.append("numero_referencia", referencia.trim());
      formData.append("fecha_pago", fechaPago);
      formData.append("monto_reportado_bs", montoReportado.trim());
      formData.append("captura_comprobante", capturaArchivo);

      const res = await apiAuthFetch<{ ok: boolean; referencia?: string }>(
        `/pagos/ordenes/${encodeURIComponent(orden.codigo_orden)}/reportar-pago/`,
        {
          method: "POST",
          body: formData,
        }
      );
      if (res.ok) {
        setConciliado(true);
        setRefConciliada(res.referencia || referencia.trim());
        onConciliado?.();
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error al conciliar el Pago Móvil.");
    } finally {
      setEnviando(false);
    }
  };

  const receptor = orden?.datos_destino_ente;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
        <div className="flex items-start gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0F294A] text-white">
            <CreditCard className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[#0F294A]">
              Pago Móvil Interbancario (Tasa Oficial BCV congelada 24h)
            </h3>
            <p className="mt-0.5 text-xs text-slate-500">
              Realiza el Pago Móvil con los datos abajo, reporta la referencia y adjunta la captura del comprobante.
            </p>
          </div>
        </div>
        {orden && (
          <span className="rounded-lg bg-slate-100 px-2.5 py-1 font-mono text-[11px] font-bold text-[#0F294A]">
            {orden.codigo_orden}
          </span>
        )}
      </div>

      {cargandoOrden ? (
        <div className="flex items-center gap-2 py-6 text-xs text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin text-[#1D4ED8]" />
          Congelando tasa BCV oficial y generando orden de pago...
        </div>
      ) : conciliado ? (
        <div className="mt-4 flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-800">
          <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
          <div>
            <p className="font-bold">Pago Móvil conciliado y comprobante sellado en bóveda</p>
            <p className="mt-0.5">
              Referencia <span className="font-mono font-bold">{refConciliada}</span> · Monto{" "}
              <span className="font-mono font-bold">Bs. {orden?.monto_bs}</span>. Tu expediente avanzó a revisión documental.
            </p>
          </div>
        </div>
      ) : (
        <>
          {/* Datos del receptor BNC para copiar en 1 clic */}
          {orden && receptor && (
            <div className="mt-4 grid gap-2.5 rounded-xl border border-blue-200/80 bg-blue-50/40 p-4 sm:grid-cols-2">
              {[
                {
                  id: "banco",
                  label: "Banco Receptor",
                  display: `${receptor.banco_codigo} · ${receptor.banco_nombre}`,
                  copiar: receptor.banco_codigo,
                },
                {
                  id: "cedula",
                  label: "Cédula / Documento",
                  display: receptor.rif_ente,
                  copiar: receptor.cedula_receptor || "32235546",
                },
                {
                  id: "telefono",
                  label: "Teléfono Pago Móvil",
                  display: receptor.telefono_formateado || "0414-3387659",
                  copiar: receptor.telefono_ente || "04143387659",
                },
                {
                  id: "monto",
                  label: `Monto Exacto ($${orden.monto_usd} × Bs. ${orden.tasa_bcv_congelada})`,
                  display: `Bs. ${Number(orden.monto_bs).toLocaleString("es-VE", { minimumFractionDigits: 2 })}`,
                  copiar: orden.monto_bs,
                },
              ].map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-2 rounded-lg border border-white bg-white px-3 py-2"
                >
                  <div className="min-w-0">
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                      {item.label}
                    </p>
                    <p className="truncate font-mono text-xs font-bold text-[#0F294A]">
                      {item.display}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => void copiarValor(item.id, item.copiar)}
                    className="inline-flex shrink-0 items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-[10px] font-semibold text-slate-600 hover:bg-slate-50"
                  >
                    {copiadoCampo === item.id ? (
                      <>
                        <Check className="h-3 w-3 text-emerald-600" />
                        Copiado
                      </>
                    ) : (
                      <>
                        <Copy className="h-3 w-3" />
                        Copiar
                      </>
                    )}
                  </button>
                </div>
              ))}
            </div>
          )}

          {error && (
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleReportarPago} className="mt-4 space-y-3.5">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Banco emisor (27 bancos SUDEBAN)
                </label>
                <CustomSelect
                  searchable
                  ariaLabel="Banco emisor"
                  value={bancoEmisor}
                  onChange={setBancoEmisor}
                  placeholder="Selecciona tu banco"
                  options={bancos.map((b) => ({
                    value: b.codigo,
                    label: `${b.codigo} · ${b.nombre}`,
                  }))}
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Número de referencia bancaria
                </label>
                <input
                  type="text"
                  required
                  inputMode="numeric"
                  minLength={6}
                  maxLength={20}
                  value={referencia}
                  onChange={(e) => setReferencia(e.target.value.replace(/\D/g, ""))}
                  placeholder="Ej. 0048291038"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 font-mono text-sm text-[#0F294A] focus:border-[#1D4ED8] focus:bg-white focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Teléfono desde donde pagaste
                </label>
                <input
                  type="text"
                  required
                  value={telefonoEmisor}
                  onChange={(e) => setTelefonoEmisor(e.target.value)}
                  placeholder="04143387659"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 font-mono text-sm text-[#0F294A] focus:border-[#1D4ED8] focus:bg-white focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Cédula del titular de la cuenta
                </label>
                <input
                  type="text"
                  required
                  value={cedulaTitular}
                  onChange={(e) => setCedulaTitular(e.target.value.toUpperCase())}
                  placeholder="V-32235546"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 font-mono text-sm text-[#0F294A] focus:border-[#1D4ED8] focus:bg-white focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Fecha del Pago Móvil
                </label>
                <input
                  type="date"
                  required
                  max="2027-12-31"
                  value={fechaPago}
                  onChange={(e) => setFechaPago(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-[#0F294A] focus:border-[#1D4ED8] focus:bg-white focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Monto transferido (Bs.)
                </label>
                <input
                  type="text"
                  required
                  value={montoReportado}
                  onChange={(e) => setMontoReportado(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 font-mono text-sm text-[#0F294A] focus:border-[#1D4ED8] focus:bg-white focus:outline-none"
                />
              </div>
            </div>

            {/* Carga obligatoria de captura del comprobante de Pago Móvil */}
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs font-semibold text-[#0F294A]">
                  <ImageUp className="h-4 w-4 text-[#1D4ED8]" />
                  <span>
                    {capturaArchivo
                      ? `Captura adjunta: ${capturaArchivo.name}`
                      : "Sube la captura del comprobante de Pago Móvil (obligatorio)"}
                  </span>
                </div>
                <label className="cursor-pointer rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#163A66]">
                  {capturaArchivo ? "Cambiar captura" : "Seleccionar captura"}
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp,.pdf"
                    onChange={(e) => setCapturaArchivo(e.target.files?.[0] || null)}
                    className="hidden"
                  />
                </label>
              </div>
            </div>

            <button
              type="submit"
              disabled={enviando}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#1D4ED8] px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:opacity-60"
            >
              {enviando ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <ShieldCheck className="h-4 w-4" />
              )}
              {enviando ? "Conciliando Pago Móvil..." : "Reportar Pago Móvil y adjuntar captura"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}
