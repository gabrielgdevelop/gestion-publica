import { apiFetch } from "@/core/api/apiClient";
import type { TramiteResumen } from "../types/catalogo.types";

const TRAMITES_RESPALDO: TramiteResumen[] = [
  {
    id: "1",
    slug: "renovacion-cedula",
    titulo: "Renovación de Cédula de Identidad",
    descripcionCorta: "Actualiza tu documento de identidad con validación biométrica directa sin consignar copias físicas.",
    categoria: "Identidad",
    institucion: { id: "saime", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación" },
    tiempo_estimado: "1 día hábil",
    costo_base: "Exonerado",
    requiere_inmueble: false,
    version: "v2.1",
  },
  {
    id: "2",
    slug: "actualizacion-rif",
    titulo: "Inscripción o Actualización de RIF",
    descripcionCorta: "Verifica qué recaudos necesitas según tu condición fiscal con cruce automático SENIAT.",
    categoria: "Tributario",
    institucion: { id: "seniat", siglas: "SENIAT", nombre: "Servicio Nacional Integrado de Administración Tributaria" },
    tiempo_estimado: "Inmediato",
    costo_base: "Exonerado",
    requiere_inmueble: false,
    version: "v1.4",
  },
  {
    id: "3",
    slug: "protocolizacion-compra-venta-inmueble",
    titulo: "Protocolización de Compra-Venta de Inmueble",
    descripcionCorta: "Protocoliza la transferencia inmobiliaria cruzando automáticamente SENIAT, Catastro Municipal y BANAVIH.",
    categoria: "Inmobiliario",
    institucion: { id: "reg-inmob", siglas: "REG_INMOB", nombre: "Registro Público Inmobiliario (SAREN)" },
    tiempo_estimado: "5 días hábiles",
    costo_base: "Según avalúo",
    requiere_inmueble: true,
    version: "v2.0",
  },
  {
    id: "4",
    slug: "cedula-catastral-municipal",
    titulo: "Emisión y Renovación de Cédula Catastral",
    descripcionCorta: "Obtén o actualiza la ficha catastral de tu inmueble con validación registral automática.",
    categoria: "Inmobiliario",
    institucion: { id: "catastro", siglas: "CATASTRO_CARONI", nombre: "Dirección de Catastro Municipal" },
    tiempo_estimado: "3 días hábiles",
    costo_base: "450 VES",
    requiere_inmueble: true,
    version: "v1.2",
  },
  {
    id: "5",
    slug: "registro-titulo-universitario",
    titulo: "Protocolización de Título Universitario",
    descripcionCorta: "Valida tu título profesional ante el Registro Principal sin duplicar documentos.",
    categoria: "Registros",
    institucion: { id: "saren", siglas: "SAREN", nombre: "Servicio Autónomo de Registros y Notarías" },
    tiempo_estimado: "3 días hábiles",
    costo_base: "0.15 Petro equiv.",
    requiere_inmueble: false,
    version: "v3.0",
  },
  {
    id: "6",
    slug: "titulo-tierra-urbana-intu",
    titulo: "Regularización y Título de Tierra Urbana",
    descripcionCorta: "Tramita la adjudicación y regularización de parcela urbana con cruce automático ante Catastro y SAIME.",
    categoria: "Vivienda",
    institucion: { id: "intu", siglas: "INTU", nombre: "Instituto Nacional de Tierras Urbanas" },
    tiempo_estimado: "15 días hábiles",
    costo_base: "Exonerado",
    requiere_inmueble: true,
    version: "v1.0",
  },
];

export async function obtenerTramites(): Promise<TramiteResumen[]> {
  try {
    return await apiFetch<TramiteResumen[]>("/tramites/");
  } catch {
    return TRAMITES_RESPALDO;
  }
}
