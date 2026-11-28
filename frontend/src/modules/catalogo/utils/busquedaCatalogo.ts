import type { CategoriaTramite, TramiteResumen } from "../types/catalogo.types";

export const CATEGORIAS: ("Todas" | CategoriaTramite)[] = [
  "Todas",
  "Identidad",
  "Tributario",
  "Registros",
];

export const ENTES_BASE = [
  "Todos",
  "SAIME",
  "SENIAT",
  "SAREN",
  "INTT",
  "SUNAVI_CAT",
  "SAPI",
  "RNC_MUN",
  "MPPE_CDCE",
] as const;

export type EnteFiltro = (typeof ENTES_BASE)[number];

export interface SugerenciaRapida {
  etiqueta: string;
  slug: string;
}

export const SUGERENCIAS_RAPIDAS: SugerenciaRapida[] = [
  { etiqueta: "Renovar cédula", slug: "renovacion-cedula-identidad" },
  { etiqueta: "Pasaporte SAIME", slug: "emision-pasaporte-ordinario" },
  { etiqueta: "Inscripción RIF", slug: "inscripcion-rif-primera-vez" },
  { etiqueta: "Licencia 3er Grado", slug: "licencia-conducir-3er-grado" },
  { etiqueta: "Título SAREN", slug: "protocolizacion-titulo-universitario" },
  { etiqueta: "Título Bachiller (DEA)", slug: "copia-certificada-titulo-cdce" },
];

const INTENCIONES_POR_SLUG: Record<string, string> = {
  "renovacion-cedula-identidad":
    "cedula identidad renovar renovacion extravio extraviada perdi perdida robo robada deterioro vencida vencio duplicado saime",
  "emision-pasaporte-ordinario":
    "pasaporte emision ordinario express expreso habilitacion 48h viaje viajar prorroga nino menor saime",
  "anulacion-pasaporte-saime":
    "anular anulacion pasaporte extraviado robado perdido serial saime",
  "inscripcion-rif-primera-vez":
    "rif registro informacion fiscal primera vez inscripcion seniat natural comprobante",
  "recuperacion-actualizacion-rif":
    "rif actualizar recuperar renovar domicilio seniat comprobante",
  "protocolizacion-titulo-universitario":
    "titulo universitario universidad grado profesional protocolizar protocolizacion registro principal saren",
  "constitucion-empresa-mercantil":
    "acta constitutiva empresa compania mercantil constituir firma personal pyme emprendimiento saren",
  "licencia-conducir-3er-grado":
    "licencia conducir carro vehiculo juvenil 16 17 3er grado intt transporte",
  "solvencia-catastro-municipal":
    "catastro inmueble vivienda solvencia derecho frente sunavi propiedad",
  "registro-marca-comercial":
    "marca logo sapi propiedad intelectual patente comercial",
  "inscripcion-registro-contratistas":
    "rnc contratistas licitacion empresa estado",
  "copia-certificada-titulo-cdce":
    "titulo bachiller notas certificadas plantel cerrado dea zona educativa mppe cdce",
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

function normalizar(texto: string | undefined | null): string {
  return String(texto || "")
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
