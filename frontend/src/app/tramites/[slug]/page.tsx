import { Navbar } from "@/core/layout/Navbar";
import { TramiteAsistenteView } from "@/modules/prevalidacion/components/TramiteAsistenteView";

interface TramiteDetallePageProps {
  params: Promise<{ slug: string }>;
}

export default async function TramiteDetallePage({ params }: TramiteDetallePageProps) {
  const { slug } = await params;

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <TramiteAsistenteView slug={slug} />
    </div>
  );
}
