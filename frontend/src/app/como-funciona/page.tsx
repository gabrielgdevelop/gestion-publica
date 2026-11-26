import { Navbar } from "@/core/layout/Navbar";
import { ComoFuncionaView } from "@/modules/guia/components/ComoFuncionaView";

export default function ComoFuncionaPage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <ComoFuncionaView />
    </div>
  );
}
