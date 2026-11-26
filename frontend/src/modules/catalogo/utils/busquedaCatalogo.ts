import type { CategoriaTramite, TramiteResumen } from "../types/catalogo.types";

export const CATEGORIAS: ("Todas" | CategoriaTramite)[] = [
  "Todas",
  "Identidad",
  "Tributario",
  "Registros",
];

export const ENTES_BASE = ["Todos", "SAIME", "SAREN", "SENIAT"] as const;

export type EnteFiltro = (typeof ENTES_BASE)[number];

export const SUGERENCIAS_RAPIDAS = [
  "Renovar cédula",
  "Pasaporte SAIME",
  "Actualizar RIF",
  "Solvencia SENIAT",
  "Título SAREN",
  "Acta Mercantil",
];

const CONECTORES = new Set([
  "de",
  "del",
  "la",
  "las",
  "el",
  "los",
  "mi",
  "mis",
  "para",
  "en",
  "o",
  "y",
]);

function normalizar(texto: string): string {
  return texto
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();
}

export function coincideBusqueda(tramite: TramiteResumen, query: string): boolean {
  const limpio = normalizar(query);
  if (!limpio) return true;

  const base = normalizar(
    `${tramite.titulo} ${tramite.descripcionCorta} ${tramite.categoria} ${tramite.institucion.siglas} ${tramite.institucion.nombre} ${tramite.slug.replaceAll("-", " ")}`
  );

  if (base.includes(limpio)) return true;

  const tokens = limpio
    .split(/\s+/)
    .filter((tok) => tok.length > 1 && !CONECTORES.has(tok));

  if (tokens.length === 0) return true;

  return tokens.every((tok) => {
    const raiz = tok.length >= 6 ? tok.slice(0, tok.length - 2) : tok;
    return base.includes(tok) || base.includes(raiz);
  });
}
