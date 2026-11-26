import Link from "next/link";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { RecorridoExplicativo } from "@/modules/catalogo/components/RecorridoExplicativo";

const ETAPAS_FLUJO = [
  { paso: "1", nombre: "Borrador", desc: "Expediente creado con tus requisitos exactos." },
  { paso: "2", nombre: "En revisión", desc: "El funcionario del ente audita tus recaudos." },
  { paso: "3", nombre: "Pre-validado QR", desc: "Recaudos conformes; ya puedes agendar cita." },
  { paso: "4", nombre: "Cita agendada", desc: "Día, hora y sede confirmados." },
  { paso: "5", nombre: "En taquilla", desc: "Atención presencial escaneando tu QR." },
  { paso: "6", nombre: "Finalizado", desc: "Trámite aprobado y entregado." },
];

export function ComoFuncionaView() {
  return (
    <main className="pb-20">
      <RecorridoExplicativo />

      <section className="mx-auto max-w-6xl px-4 pt-4 sm:px-6 lg:px-8">
        <div className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-8">
          <h2 className="text-xl font-bold tracking-tight text-[#0F294A] sm:text-2xl">
            Estados por los que pasa tu expediente
          </h2>
          <p className="mt-1.5 text-sm text-slate-500">
            Desde tu panel personal verás en qué etapa está tu documentación en todo momento y recibirás aviso inmediato si un funcionario solicita reemplazar algún archivo.
          </p>

          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {ETAPAS_FLUJO.map((etapa) => (
              <div
                key={etapa.paso}
                className="card-focus-hover flex items-start gap-3 rounded-2xl border border-slate-200/80 bg-[#F8FAFC] p-4"
              >
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#2563EB]/10 font-mono text-xs font-bold text-[#2563EB]">
                  {etapa.paso}
                </span>
                <div>
                  <p className="flex items-center gap-1.5 text-sm font-bold text-[#0F294A]">
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#2563EB]" />
                    {etapa.nombre}
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500">{etapa.desc}</p>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-7 flex flex-wrap items-center justify-between gap-4 border-t border-slate-100 pt-6">
            <p className="text-sm font-medium text-slate-500">
              ¿Listo para comenzar tu trámite con SAIME, SAREN o SENIAT?
            </p>
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-full bg-[#2563EB] px-5 py-3 text-sm font-semibold text-white shadow-[0_4px_14px_rgba(37,99,235,0.28)] transition hover:bg-blue-700"
            >
              Ir al catálogo de trámites
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}
