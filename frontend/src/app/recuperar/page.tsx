"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, CheckCircle2, FileWarning, GraduationCap, IdCard, LifeBuoy, Plane, ReceiptText, Search } from "lucide-react";
import { apiFetch } from "@/core/api/apiClient";
import { Navbar } from "@/core/layout/Navbar";

interface DiagnosticoRespuesta {
  tipo: string;
  encontrado: boolean;
  codigo?: string;
  titulo?: string;
  mensaje?: string;
  estatus_plantel?: string;
  enrutamiento?: string;
  tipo_cobro?: string;
  accion_sugerida?: string;
  pasos?: string[];
  plantel?: {
    codigo_dea: string;
    nombre_plantel: string;
    estado_entidad: string;
    municipio: string;
    estatus: string;
    zona_educativa_custodia: string;
  };
}

const OPCIONES_PERDIDA = [
  { id: "titulo_bachiller", label: "Título de Bachiller / Notas (MPPE DEA)", icon: GraduationCap, desc: "Consulta si tu liceo está activo o cerrado (custodia Zona Educativa CDCE gratuita)." },
  { id: "cedula", label: "Cédula de Identidad (SAIME)", icon: IdCard, desc: "Ruta gratuita por extravío o robo con denuncia." },
  { id: "pasaporte", label: "Pasaporte Extraviado (SAIME)", icon: Plane, desc: "Anulación obligatoria de serial antes de emitir un nuevo pasaporte." },
  { id: "rif", label: "Comprobante de RIF (SENIAT)", icon: ReceiptText, desc: "Recuperación y descarga inmediata de tu RIF vitalicio." },
];

export default function RecuperarDocumentosPage() {
  const [tipo, setTipo] = useState("titulo_bachiller");
  const [codigoDea, setCodigoDea] = useState("S0987D1504");
  const [cargando, setCargando] = useState(false);
  const [resultado, setResultado] = useState<DiagnosticoRespuesta | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDiagnosticar = async (e: React.FormEvent) => {
    e.preventDefault();
    setCargando(true);
    setError(null);
    try {
      const data = await apiFetch<DiagnosticoRespuesta>("/tramites/recuperar/diagnosticar/", {
        method: "POST",
        body: JSON.stringify({
          tipo_documento: tipo,
          codigo_dea: tipo === "titulo_bachiller" ? codigoDea : "",
        }),
      });
      setResultado(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo completar el diagnóstico.");
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        <div className="mb-5">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver al portal
          </Link>
        </div>
        <div className="mb-8 border-b border-slate-200 pb-6">
        <div className="inline-flex items-center gap-2 rounded-md bg-slate-100 px-3 py-1 text-xs font-semibold text-[#0F294A]">
          <LifeBuoy className="h-3.5 w-3.5 text-[#1D4ED8]" />
          Asistente de Recuperación Documental
        </div>
        <h1 className="mt-3 text-2xl font-bold text-[#0F294A] sm:text-3xl">
          Recuperación de Documentos Perdidos y Planteles Cerrados
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Selecciona el documento extraviado o consulta el Código DEA de tu plantel educativo para conocer la ruta legal exacta y su costo oficial.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {OPCIONES_PERDIDA.map((op) => {
          const Icon = op.icon;
          const activo = tipo === op.id;
          return (
            <button
              key={op.id}
              type="button"
              onClick={() => {
                setTipo(op.id);
                setResultado(null);
              }}
              className={`flex items-start gap-3 rounded-xl border p-4 text-left transition ${
                activo
                  ? "border-[#0F294A] bg-white ring-2 ring-[#0F294A]/15"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div className={`rounded-lg p-2 ${activo ? "bg-[#0F294A] text-white" : "bg-slate-100 text-slate-600"}`}>
                <Icon className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-semibold text-[#0F294A]">{op.label}</p>
                <p className="mt-0.5 text-xs text-slate-500">{op.desc}</p>
              </div>
            </button>
          );
        })}
      </div>

      <form onSubmit={handleDiagnosticar} className="mt-6 rounded-xl border border-slate-200 bg-white p-6">
        {tipo === "titulo_bachiller" && (
          <div className="mb-4">
            <label htmlFor="codigo-dea" className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Código DEA del Plantel Educativo (MPPE)
            </label>
            <div className="mt-2 flex flex-col gap-2 sm:flex-row">
              <input
                id="codigo-dea"
                type="text"
                value={codigoDea}
                onChange={(e) => setCodigoDea(e.target.value.toUpperCase())}
                placeholder="Ej. S0987D1504 (cerrado) o S0123D0101 (activo)"
                className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2.5 font-mono text-sm text-[#0F294A] focus:border-[#1D4ED8] focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setCodigoDea("S0987D1504")}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50"
              >
                Probar Cerrado (S0987D1504)
              </button>
              <button
                type="button"
                onClick={() => setCodigoDea("S0123D0101")}
                className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50"
              >
                Probar Activo (S0123D0101)
              </button>
            </div>
          </div>
        )}

        <button
          type="submit"
          disabled={cargando}
          className="inline-flex items-center gap-2 rounded-lg bg-[#0F294A] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#163A66] disabled:opacity-60"
        >
          <Search className="h-4 w-4" />
          {cargando ? "Consultando ente federado..." : "Diagnosticar ruta oficial"}
        </button>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700">
            {error}
          </div>
        )}
      </form>

      {resultado && (
        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              {resultado.estatus_plantel === "CERRADO" ? (
                <FileWarning className="h-5 w-5 text-amber-600" />
              ) : (
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              )}
              <h2 className="text-base font-bold text-[#0F294A]">
                {resultado.titulo || "Resultado del diagnóstico oficial"}
              </h2>
            </div>
            {resultado.tipo_cobro && (
              <span className="rounded-md bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                {resultado.tipo_cobro === "GRATUITO" ? "Trámite Gratuito (Bs. 0,00)" : resultado.tipo_cobro}
              </span>
            )}
          </div>

          {resultado.mensaje && (
            <p className="mt-3 text-sm leading-relaxed text-slate-700">{resultado.mensaje}</p>
          )}

          {resultado.plantel && (
            <div className="mt-4 grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-2">
              <div>
                <span className="font-semibold text-slate-500">Plantel:</span>
                <p className="font-semibold text-[#0F294A]">{resultado.plantel.nombre_plantel}</p>
              </div>
              <div>
                <span className="font-semibold text-slate-500">Estatus MPPE:</span>
                <p className="font-mono font-bold text-[#0F294A]">{resultado.plantel.estatus}</p>
              </div>
              <div className="sm:col-span-2">
                <span className="font-semibold text-slate-500">Custodia / Zona Educativa (CDCE):</span>
                <p className="font-semibold text-[#1D4ED8]">{resultado.enrutamiento}</p>
              </div>
            </div>
          )}

          {resultado.pasos && resultado.pasos.length > 0 && (
            <ol className="mt-4 list-decimal space-y-1.5 pl-5 text-sm text-slate-700">
              {resultado.pasos.map((paso, idx) => (
                <li key={idx}>{paso}</li>
              ))}
            </ol>
          )}

          {resultado.accion_sugerida && (
            <div className="mt-5">
              <Link
                href={`/tramites/${resultado.accion_sugerida}`}
                className="inline-flex items-center gap-2 rounded-lg bg-[#1D4ED8] px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700"
              >
                Iniciar trámite recomendado
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          )}
        </section>
      )}
      </main>
    </div>
  );
}
