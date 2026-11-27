import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Navbar } from "@/core/layout/Navbar";
import { InvestigacionesPanel } from "@/modules/master/components/InvestigacionesPanel";

export default function InvestigacionesPage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <div className="mb-4">
          <Link
            href="/backoffice"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-[#0F294A] transition hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver al Backoffice
          </Link>
        </div>
        <InvestigacionesPanel />
      </main>
    </div>
  );
}
