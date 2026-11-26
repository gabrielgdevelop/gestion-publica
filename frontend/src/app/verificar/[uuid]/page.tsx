import { Suspense } from "react";
import { Navbar } from "@/core/layout/Navbar";
import { VerificarQrView } from "@/modules/prevalidacion/components/VerificarQrView";

interface VerificarQrPageProps {
  params: Promise<{ uuid: string }>;
}

async function VerificarQrContenido({ params }: VerificarQrPageProps) {
  const { uuid } = await params;
  return <VerificarQrView identificador={decodeURIComponent(uuid)} />;
}

export default function VerificarQrPage({ params }: VerificarQrPageProps) {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <Suspense
        fallback={
          <div className="mx-auto max-w-3xl px-4 py-24 text-center text-sm text-slate-400">
            Verificando comprobante QR...
          </div>
        }
      >
        <VerificarQrContenido params={params} />
      </Suspense>
    </div>
  );
}
