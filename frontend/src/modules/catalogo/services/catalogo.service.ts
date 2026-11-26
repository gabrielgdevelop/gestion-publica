import { apiFetch } from "@/core/api/apiClient";
import type { TramiteResumen } from "../types/catalogo.types";

const TRAMITES_RESPALDO: TramiteResumen[] = [
  {
    id: "1",
    slug: "renovacion-cedula",
    titulo: "Renovación de Cédula de Identidad",
    descripcionCorta: "Actualiza tu documento de identidad sin consignar copias que el Estado ya posee.",
    categoria: "Identidad",
    institucion: { id: "saime", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación" },
    version: "v2.1",
  },
  {
    id: "2",
    slug: "actualizacion-rif",
    titulo: "Inscripción o Actualización de RIF",
    descripcionCorta: "Verifica qué recaudos necesitas según tu condición fiscal en menos de 2 minutos.",
    categoria: "Tributario",
    institucion: { id: "seniat", siglas: "SENIAT", nombre: "Servicio Nacional Integrado de Administración Tributaria" },
    version: "v1.4",
  },
  {
    id: "3",
    slug: "registro-titulo-universitario",
    titulo: "Protocolización de Título Universitario",
    descripcionCorta: "Valida tu título profesional ante el Registro Principal sin duplicar documentos.",
    categoria: "Registros",
    institucion: { id: "saren", siglas: "SAREN", nombre: "Servicio Autónomo de Registros y Notarías" },
    version: "v3.0",
  },
];

export async function obtenerTramites(): Promise<TramiteResumen[]> {
  try {
    return await apiFetch<TramiteResumen[]>("/tramites/");
  } catch {
    return TRAMITES_RESPALDO;
  }
}