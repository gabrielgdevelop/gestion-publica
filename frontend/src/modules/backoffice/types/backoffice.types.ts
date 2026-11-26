export interface FiltrosBackoffice {
  q?: string;
  estado?: string;
  tipo_entidad?: string;
  institucion?: string;
}

export interface TipoEntidadCatalogo {
  id: string;
  codigo: string;
  nombre: string;
  descripcion: string;
}

export interface VersionarTramitePayload {
  titulo?: string;
  descripcion_corta?: string;
  tiempo_estimado?: string;
  costo_base?: string;
  vigencia?: string;
  canal?: string;
}
