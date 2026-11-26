import { Suspense } from "react";
import { Navbar } from "@/core/layout/Navbar";
import { TramiteAsistenteView } from "@/modules/prevalidacion/components/TramiteAsistenteView";

interface TramiteDetallePageProps {
  params: Promise<{ slug: string }>;
}

async function TramiteDetalleContenido({ params }: TramiteDetallePageProps) {
  const { slug } = await params;
  return <TramiteAsistenteView slug={slug} />;
}

export default function TramiteDetallePage({ params }: TramiteDetallePageProps) {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <Suspense
        fallback={
          <div className="mx-auto max-w-4xl px-4 py-24 text-center text-sm text-slate-400">
            Cargando asistente del trámite...
          </div>
        }
      >
        <TramiteDetalleContenido params={params} />
      </Suspense>
    </div>
  );
}
