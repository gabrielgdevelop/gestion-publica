export type CategoriaTramite = "Identidad" | "Tributario" | "Registros" | "Salud" | "Vivienda";

export interface Institucion {
  id: string;
  siglas: string;
  nombre: string;
}

export interface TramiteResumen {
  id: string;
  slug: string;
  titulo: string;
  descripcionCorta: string;
  categoria: CategoriaTramite;
  institucion: Institucion;
  tiempoEstimado: string;
  costo: string;
  vigencia: string;
  canal: "En línea" | "Presencial" | "Mixto";
  version: string;
}