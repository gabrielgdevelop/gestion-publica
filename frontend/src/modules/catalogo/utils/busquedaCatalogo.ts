import type { CategoriaTramite, TramiteResumen } from "../types/catalogo.types";

export const CATEGORIAS: ("Todas" | CategoriaTramite)[] = [
  "Todas",
  "Identidad",
  "Tributario",
  "Registros",
];

export const ENTES_BASE = ["Todos", "SAIME", "SAREN", "SENIAT"] as const;

export type EnteFiltro = (typeof ENTES_BASE)[number];

export interface SugerenciaRapida {
  etiqueta: string;
  slug: string;
}

export const SUGERENCIAS_RAPIDAS: SugerenciaRapida[] = [
  { etiqueta: "Renovar cédula", slug: "renovacion-cedula" },
  { etiqueta: "Pasaporte SAIME", slug: "pasaporte-ordinario-saime" },
  { etiqueta: "Actualizar RIF", slug: "actualizacion-rif" },
  { etiqueta: "Solvencia SENIAT", slug: "solvencia-fiscal-seniat" },
  { etiqueta: "Título SAREN", slug: "registro-titulo-universitario" },
  { etiqueta: "Acta Mercantil", slug: "registro-acta-constitutiva-saren" },
];

const INTENCIONES_POR_SLUG: Record<string, string> = {
  "renovacion-cedula":
    "cedula identidad renovar renovacion extravio extraviada perdi perdida robo robada deterioro vencida vencio duplicado saime",
  "pasaporte-ordinario-saime":
    "pasaporte emision ordinario express expreso habilitacion viaje viajar prorroga nino menor saime",
  "actualizacion-rif":
    "rif registro informacion fiscal actualizar inscripcion renovar seniat natural juridico empresa comprobante",
  "solvencia-fiscal-seniat":
    "solvencia fiscal tributaria islr declaracion impuestos constancia certificado seniat",
  "registro-titulo-universitario":
    "titulo universitario universidad grado profesional protocolizar protocolizacion registro principal saren",
  "registro-acta-constitutiva-saren":
    "acta constitutiva empresa compania mercantil constituir firma personal pyme emprendimiento saren",
};

const CONECTORES = new Set([
  "de",
  "del",
  "la",
  "las",
  "el",
  "los",
  "mi",
  "mis",
  "un",
  "una",
  "para",
  "por",
  "en",
  "o",
  "y",
  "quiero",
  "necesito",
  "como",
  "sacar",
  "hacer",
]);

function normalizar(texto: string): string {
  return texto
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();
}

function puntuarTramite(tramite: TramiteResumen, query: string): number {
  const limpio = normalizar(query);
  if (!limpio) return 1;

  const titulo = normalizar(tramite.titulo);
  const slug = normalizar(tramite.slug.replaceAll("-", " "));
  const intenciones = INTENCIONES_POR_SLUG[tramite.slug] || "";
  const base = normalizar(
    `${tramite.titulo} ${tramite.descripcionCorta} ${tramite.categoria} ${tramite.institucion.siglas} ${tramite.institucion.nombre} ${slug} ${intenciones}`
  );

  let score = 0;
  if (titulo.includes(limpio) || slug.includes(limpio)) score += 100;
  else if (base.includes(limpio)) score += 60;

  const tokens = limpio
    .split(/\s+/)
    .filter((tok) => tok.length > 1 && !CONECTORES.has(tok));

  if (tokens.length === 0) return score > 0 ? score : 1;

  let coincidencias = 0;
  for (const tok of tokens) {
    const raiz = tok.length >= 6 ? tok.slice(0, tok.length - 2) : tok;
    if (titulo.includes(tok) || slug.includes(tok)) {
      coincidencias += 1;
      score += 30;
    } else if (base.includes(tok) || base.includes(raiz)) {
      coincidencias += 1;
      score += 15;
    }
  }

  return coincidencias === tokens.length ? score : 0;
}

export function coincideBusqueda(tramite: TramiteResumen, query: string): boolean {
  return puntuarTramite(tramite, query) > 0;
}

export function buscarTramitesRankeados(
  tramites: TramiteResumen[],
  query: string
): TramiteResumen[] {
  const limpio = normalizar(query);
  if (!limpio) return [];

  return tramites
    .map((tramite) => ({ tramite, score: puntuarTramite(tramite, limpio) }))
    .filter((item) => item.score > 0)
    .sort((a, b) => b.score - a.score)
    .map((item) => item.tramite);
}
