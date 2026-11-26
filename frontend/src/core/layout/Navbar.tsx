import Link from "next/link";
import Image from "next/image";

export function Navbar() {
  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0F294A]/5 p-1">
            <Image
              src="/imgs/logo-mincyt.png"
              alt="Logo MINCYT"
              width={32}
              height={32}
              className="object-contain"
              priority
            />
          </div>
          <div className="leading-tight">
            <span className="block text-sm font-bold tracking-tight text-[#0F294A]">
              Trámites<span className="text-[#2563EB]">VE</span>
            </span>
            <span className="block text-[11px] font-medium text-slate-500">
              Guía Única Ciudadana · MINCYT
            </span>
          </div>
        </Link>

        <div className="hidden items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50/70 px-3 py-1 text-xs font-medium text-emerald-800 sm:flex">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          Interoperabilidad activa
        </div>
      </div>
    </header>
  );
}