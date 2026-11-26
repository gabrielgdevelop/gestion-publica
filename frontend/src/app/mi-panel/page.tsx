import { Navbar } from "@/core/layout/Navbar";
import { MiPanelView } from "@/modules/prevalidacion/components/MiPanelView";

export default function MiPanelPage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <MiPanelView />
    </div>
  );
}
