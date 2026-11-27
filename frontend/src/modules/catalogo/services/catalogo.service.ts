import { apiFetch } from "@/core/api/apiClient";
import type { TramiteResumen } from "../types/catalogo.types";

const TRAMITES_RESPALDO: TramiteResumen[] = [
  {
    id: "1",
    slug: "renovacion-cedula-identidad",
    titulo: "Renovación de Cédula de Identidad",
    descripcionCorta: "Renueva tu cédula venezolana por vencimiento, deterioro o extravío sin costo.",
    categoria: "Identidad",
    institucion: { id: "1", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación, Migración y Extranjería" },
    tiempo_estimado: "1 día hábil",
    costo_base: "Gratuito",
    version: "v1.0",
  },
  {
    id: "2",
    slug: "emision-pasaporte-ordinario",
    titulo: "Emisión de Pasaporte Electrónico",
    descripcionCorta: "Solicita tu pasaporte ordinario o habilitado 48h con validación SAIME y arancel BCV.",
    categoria: "Identidad",
    institucion: { id: "1", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación, Migración y Extranjería" },
    tiempo_estimado: "8 días hábiles",
    costo_base: "$108 – $350 (tasa BCV)",
    version: "v1.0",
  },
  {
    id: "4",
    slug: "inscripcion-rif-primera-vez",
    titulo: "Inscripción de RIF por Primera Vez",
    descripcionCorta: "Obtén tu Registro Único de Información Fiscal (RIF) en línea con validación directa ante el SENIAT.",
    categoria: "Tributario",
    institucion: { id: "2", siglas: "SENIAT", nombre: "Servicio Nacional Integrado de Administración Aduanera y Tributaria" },
    tiempo_estimado: "Inmediato",
    costo_base: "Gratuito",
    version: "v1.0",
  },
  {
    id: "6",
    slug: "protocolizacion-titulo-universitario",
    titulo: "Protocolización de Título Universitario",
    descripcionCorta: "Registra tu título universitario ante el Registro Principal SAREN con validación académica.",
    categoria: "Registros",
    institucion: { id: "3", siglas: "SAREN", nombre: "Servicio Autónomo de Registros y Notarías" },
    tiempo_estimado: "5 días hábiles",
    costo_base: "$25 (tasa BCV)",
    version: "v1.0",
  },
  {
    id: "8",
    slug: "licencia-conducir-3er-grado",
    titulo: "Licencia de Conducir 3er Grado (Particular / Juvenil)",
    descripcionCorta: "Emisión o renovación de licencia de conducir particular. Jóvenes de 16-17 años con autorización notariada.",
    categoria: "Identidad",
    institucion: { id: "4", siglas: "INTT", nombre: "Instituto Nacional de Transporte Terrestre" },
    tiempo_estimado: "3 días hábiles",
    costo_base: "$35 (tasa BCV)",
    version: "v1.0",
  },
  {
    id: "12",
    slug: "copia-certificada-titulo-cdce",
    titulo: "Copia Certificada de Título de Bachiller y Notas (MPPE / CDCE)",
    descripcionCorta: "Recupera tu título de bachiller o notas certificadas por Código DEA. Plantel cerrado enruta gratis a CDCE.",
    categoria: "Registros",
    institucion: { id: "8", siglas: "MPPE_CDCE", nombre: "Ministerio de Educación · Zonas Educativas (CDCE)" },
    tiempo_estimado: "5 días hábiles",
    costo_base: "Gratuito",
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
