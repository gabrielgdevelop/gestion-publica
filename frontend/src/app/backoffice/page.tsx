import { Navbar } from "@/core/layout/Navbar";
import { BackofficeView } from "@/modules/backoffice/components/BackofficeView";

export default function BackofficePage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <BackofficeView />
    </div>
  );
}
