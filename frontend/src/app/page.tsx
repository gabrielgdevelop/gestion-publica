import { Suspense } from "react";
import { Navbar } from "@/core/layout/Navbar";
import { CatalogoView } from "@/modules/catalogo/components/CatalogoView";
import { obtenerTramites } from "@/modules/catalogo/services/catalogo.service";

async function CatalogoCargado() {
  const tramites = await obtenerTramites();
  return <CatalogoView tramitesIniciales={tramites} />;
}

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <Suspense
        fallback={
          <div className="mx-auto max-w-4xl px-4 py-24 text-center text-sm text-slate-400">
            Cargando catálogo ciudadano...
          </div>
        }
      >
        <CatalogoCargado />
      </Suspense>
    </div>
  );
}
