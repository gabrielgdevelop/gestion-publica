import { apiFetch } from "@/core/api/apiClient";
import type { TramiteResumen } from "../types/catalogo.types";

const TRAMITES_RESPALDO: TramiteResumen[] = [
  {
    id: "1",
    slug: "renovacion-cedula",
    titulo: "Renovación de Cédula de Identidad",
    descripcionCorta: "Actualiza tu documento de identidad con validación directa de identidad y cita en sede SAIME.",
    categoria: "Identidad",
    institucion: { id: "saime", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación" },
    tiempo_estimado: "1 día hábil",
    costo_base: "Exonerado",
    version: "v2.1",
  },
  {
    id: "2",
    slug: "pasaporte-ordinario-saime",
    titulo: "Emisión de Pasaporte Ordinario",
    descripcionCorta: "Solicita tu pasaporte electrónico con validación biométrica SAIME, pago de arancel y cita presencial.",
    categoria: "Identidad",
    institucion: { id: "saime", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación" },
    tiempo_estimado: "8 días hábiles",
    costo_base: "Según modalidad",
    version: "v1.3",
  },
  {
    id: "3",
    slug: "actualizacion-rif",
    titulo: "Inscripción o Actualización de RIF",
    descripcionCorta: "Actualiza tu Registro de Información Fiscal natural o jurídico con verificación directa ante SAIME y SENIAT.",
    categoria: "Tributario",
    institucion: { id: "seniat", siglas: "SENIAT", nombre: "Servicio Nacional Integrado de Administración Tributaria" },
    tiempo_estimado: "24 horas",
    costo_base: "Exonerado",
    version: "v1.4",
  },
  {
    id: "4",
    slug: "solvencia-fiscal-seniat",
    titulo: "Certificado de Solvencia Fiscal Electrónica",
    descripcionCorta: "Emite tu constancia de solvencia tributaria verificando RIF y última declaración ISLR ante SENIAT.",
    categoria: "Tributario",
    institucion: { id: "seniat", siglas: "SENIAT", nombre: "Servicio Nacional Integrado de Administración Tributaria" },
    tiempo_estimado: "2 días hábiles",
    costo_base: "Exonerado",
    version: "v1.0",
  },
  {
    id: "5",
    slug: "registro-titulo-universitario",
    titulo: "Protocolización de Título Universitario",
    descripcionCorta: "Registra tu título profesional ante el Registro Principal SAREN validando identidad y consignando recaudos en digital.",
    categoria: "Registros",
    institucion: { id: "saren", siglas: "SAREN", nombre: "Servicio Autónomo de Registros y Notarías" },
    tiempo_estimado: "3 días hábiles",
    costo_base: "650 VES",
    version: "v3.0",
  },
  {
    id: "6",
    slug: "registro-acta-constitutiva-saren",
    titulo: "Registro de Acta Constitutiva Mercantil",
    descripcionCorta: "Constituye tu empresa o firma personal ante el Registro Mercantil SAREN con revisión previa documental.",
    categoria: "Registros",
    institucion: { id: "saren", siglas: "SAREN", nombre: "Servicio Autónomo de Registros y Notarías" },
    tiempo_estimado: "5 días hábiles",
    costo_base: "1.800 VES",
    version: "v1.2",
  },
];

export async function obtenerTramites(): Promise<TramiteResumen[]> {
  try {
    return await apiFetch<TramiteResumen[]>("/tramites/");
  } catch {
    return TRAMITES_RESPALDO;
  }
}
