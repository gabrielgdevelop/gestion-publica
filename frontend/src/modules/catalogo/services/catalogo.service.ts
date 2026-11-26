import { apiFetch } from "@/core/api/apiClient";
import type { TramiteResumen } from "../types/catalogo.types";

const USE_MOCK = true; // Cambiar a false al conectar tu endpoint de Django

const TRAMITES_MOCK: TramiteResumen[] = [
  {
    id: "1",
    slug: "renovacion-cedula",
    titulo: "Renovación de Cédula de Identidad",
    descripcionCorta: "Obtén tu documento actualizado sin llevar copias que el Estado ya tiene.",
    categoria: "Identidad",
    institucion: { id: "saime", siglas: "SAIME", nombre: "Servicio Administrativo de Identificación" },
    tiempoEstimado: "15 - 30 min en taquilla",
    costo: "Gratuito",
    vigencia: "10 años",
    canal: "Mixto",
    version: "v2.1",
  },
  {
    id: "2",
    slug: "actualizacion-rif",
    titulo: "Inscripción o Actualización de RIF",
    descripcionCorta: "Verifica qué recaudos necesitas según tu condición fiscal en menos de 2 minutos.",
    categoria: "Tributario",
    institucion: { id: "seniat", siglas: "SENIAT", nombre: "Servicio Nacional Integrado de Administración Tributaria" },
    tiempoEstimado: "Inmediato (Digital)",
    costo: "Gratuito",
    vigencia: "3 años",
    canal: "En línea",
    version: "v1.4",
  },
  {
    id: "3",
    slug: "registro-titulo-universitario",
    titulo: "Registro de Título Universitario",
    descripcionCorta: "Requisitos exactos según universidad pública, privada o apoderado legal.",
    categoria: "Registros",
    institucion: { id: "saren", siglas: "SAREN", nombre: "Servicio Autónomo de Registros y Notarías" },
    tiempoEstimado: "3 a 5 días hábiles",
    costo: "Arancel variable",
    vigencia: "Permanente",
    canal: "Presencial",
    version: "v3.0",
  },
];

export async function obtenerTramites(): Promise<TramiteResumen[]> {
  if (!USE_MOCK) {
    return apiFetch<TramiteResumen[]>("/tramites/");
  }
  return TRAMITES_MOCK;
}