interface EstadoBadgeProps {
  codigo: string;
  nombre?: string;
  colorUi?: string;
}

const ESTILOS_COLOR: Record<string, string> = {
  slate: "bg-slate-100 text-slate-700 border-slate-200",
  amber: "bg-amber-50 text-amber-800 border-amber-200",
  rose: "bg-rose-50 text-rose-700 border-rose-200",
  emerald: "bg-emerald-50 text-emerald-800 border-emerald-200",
  blue: "bg-blue-50 text-blue-800 border-blue-200",
  indigo: "bg-indigo-50 text-indigo-800 border-indigo-200",
  teal: "bg-teal-50 text-teal-800 border-teal-200",
  red: "bg-red-50 text-red-700 border-red-200",
  green: "bg-green-50 text-green-800 border-green-200",
};

const COLOR_POR_CODIGO: Record<string, string> = {
  BORRADOR: "slate",
  EN_REVISION_DOCS: "amber",
  OBSERVADA: "rose",
  PREVALIDADA_QR: "emerald",
  CITA_AGENDADA: "blue",
  EN_TAQUILLA: "indigo",
  APROBADA: "teal",
  RECHAZADA: "red",
  FINALIZADA: "green",
  PENDIENTE: "slate",
  CARGADO: "blue",
  EXONERADO_INTEROPERABILIDAD: "emerald",
  EN_REVISION: "amber",
  APROBADO: "teal",
  RECHAZADO: "rose",
  VENCIDO: "red",
};

export function EstadoBadge({ codigo, nombre, colorUi }: EstadoBadgeProps) {
  const color = colorUi || COLOR_POR_CODIGO[codigo] || "slate";
  const clase = ESTILOS_COLOR[color] || ESTILOS_COLOR.slate;

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${clase}`}
    >
      {nombre || codigo.replaceAll("_", " ")}
    </span>
  );
}
