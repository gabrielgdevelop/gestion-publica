export type TipoDocumentoCodigo = "V" | "E" | "P" | "J";

export interface UsuarioSesion {
  uuid: string;
  tipoDocumento: TipoDocumentoCodigo;
  numeroDocumento: string;
  nombre: string;
  email: string;
}

export interface RegistroPasoAPasoPayload {
  tipoDocumento: TipoDocumentoCodigo;
  numeroDocumento: string;
  nombre: string;
  email: string;
  password: string;
}