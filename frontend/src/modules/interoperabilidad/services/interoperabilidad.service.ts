import { apiAuthFetch } from "@/core/api/apiClient";
import type { ResumenCruceOnceOnly } from "../types/interoperabilidad.types";

export function ejecutarCruceOnceOnly(solicitudId: string): Promise<ResumenCruceOnceOnly> {
  return apiAuthFetch<ResumenCruceOnceOnly>(
    `/interoperabilidad/solicitudes/${solicitudId}/cruzar/`,
    { method: "POST" }
  );
}
