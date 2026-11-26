import { Navbar } from "@/core/layout/Navbar";
import { CatalogoView } from "@/modules/catalogo/components/CatalogoView";
import { obtenerTramites } from "@/modules/catalogo/services/catalogo.service";

export default async function HomePage() {
  const tramites = await obtenerTramites();

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <CatalogoView tramitesIniciales={tramites} />
    </div>
  );
}