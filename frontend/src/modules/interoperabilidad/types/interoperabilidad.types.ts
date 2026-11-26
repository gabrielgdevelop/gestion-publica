export interface DetalleCruceDocumento {
  documento_id: string;
  requisito: string;
  ente_emisor: string | null;
  estado: string;
  exonerado: boolean;
  codigo_verificacion?: string;
  mensaje: string;
  datos?: Record<string, unknown>;
}

export interface ResumenCruceOnceOnly {
  solicitud_id: string;
  codigo_expediente: string;
  estado_actual: string;
  total_requisitos: number;
  exonerados_interoperabilidad: number;
  pendientes_por_adjuntar: number;
  detalle: DetalleCruceDocumento[];
}
