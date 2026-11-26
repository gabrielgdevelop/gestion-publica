import type { DireccionUsuario } from "@/modules/auth/types/auth.types";
import type { Institucion } from "@/modules/catalogo/types/catalogo.types";

export interface OpcionRegla {
  id: string;
  valor: string;
  etiqueta: string;
  orden: number;
}

export interface ReglaCondicional {
  id: string;
  clave: string;
  pregunta: string;
  orden: number;
  opciones: OpcionRegla[];
}

export interface ConceptoPago {
  id: string;
  codigo: string;
  nombre: string;
  monto: string;
  moneda: string;
  es_exoneracion: boolean;
  opcion_activadora_id?: string | null;
}

export interface CategoriaDetalle {
  id: string;
  nombre: string;
  slug: string;
  icono: string;
}

export interface TramiteDetalle {
  id: string;
  slug: string;
  titulo: string;
  descripcion_corta: string;
  categoria: CategoriaDetalle;
  institucion: Institucion;
  tiempo_estimado: string;
  costo_base: string;
  vigencia: string;
  canal: string;
  requiere_inmueble: boolean;
  requiere_cita: boolean;
  version: string;
  reglas: ReglaCondicional[];
  conceptos_pago: ConceptoPago[];
}

export interface RequisitoEvaluado {
  id: string;
  nombre: string;
  descripcion: string;
  tipo_recaudo: string;
  vigencia_dias: number | null;
  formatos_permitidos: string;
  tamano_max_mb: number;
  es_obligatorio: boolean;
  institucion_emisora: string | null;
  interoperable: boolean;
}

export interface EvaluacionCasoResponse {
  tramite_slug: string;
  version: string;
  requiere_inmueble: boolean;
  requiere_cita: boolean;
  requisitos: RequisitoEvaluado[];
  conceptos_pago: ConceptoPago[];
}

export type TipoInmueble = "VIVIENDA" | "LOCAL_COMERCIAL" | "TERRENO" | "OFICINA";

export interface Inmueble {
  id: string;
  tipo_inmueble: TipoInmueble;
  ficha_catastral: string | null;
  matricula_registral: string;
  area_terreno_m2: string | null;
  area_construccion_m2: string | null;
  propietario: string;
  direccion: DireccionUsuario;
  creado_en: string;
}

export interface CrearInmueblePayload {
  parroquia_id: string;
  detalle_direccion: string;
  punto_referencia?: string;
  tipo_inmueble: TipoInmueble;
  ficha_catastral?: string;
  matricula_registral?: string;
  area_terreno_m2?: number | null;
  area_construccion_m2?: number | null;
}

export interface SedeInstitucion {
  id: string;
  nombre: string;
  institucion_siglas: string;
  horario_atencion: string;
  capacidad_diaria_citas: number;
  activa: boolean;
  direccion: DireccionUsuario;
}
