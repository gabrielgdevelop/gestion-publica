import { Navbar } from "@/core/layout/Navbar";
import { VerificarQrView } from "@/modules/prevalidacion/components/VerificarQrView";

interface VerificarQrPageProps {
  params: Promise<{ uuid: string }>;
}

export default async function VerificarQrPage({ params }: VerificarQrPageProps) {
  const { uuid } = await params;

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <VerificarQrView identificador={decodeURIComponent(uuid)} />
    </div>
  );
}
