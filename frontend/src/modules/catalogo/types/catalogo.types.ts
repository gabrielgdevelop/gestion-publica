export type CategoriaTramite =
  | "Identidad"
  | "Tributario"
  | "Registros"
  | "Inmobiliario"
  | "Vivienda"
  | "Salud";

export interface TipoEntidadResumen {
  id: string;
  codigo: string;
  nombre: string;
}

export interface Institucion {
  id: string;
  siglas: string;
  nombre: string;
  soporta_interoperabilidad?: boolean;
  tipo_entidad?: TipoEntidadResumen;
}

export interface TramiteResumen {
  id: string;
  slug: string;
  titulo: string;
  descripcionCorta: string;
  categoria: CategoriaTramite;
  categoria_slug?: string;
  institucion: Institucion;
  tiempo_estimado?: string;
  costo_base?: string;
  requiere_inmueble?: boolean;
  requiere_cita?: boolean;
  version: string;
}
