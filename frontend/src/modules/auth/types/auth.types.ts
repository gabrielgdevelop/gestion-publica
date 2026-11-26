export type TipoPersona = "NATURAL" | "ORGANIZACION";

export interface TipoDocumento {
  id: string;
  codigo: string;
  nombre: string;
}

export interface UbicacionItem {
  id: string;
  nombre: string;
}

export interface DireccionUsuario {
  id: string;
  estado: string;
  municipio: string;
  parroquia: string;
  detalle: string;
}

export interface UsuarioSesion {
  uuid: string;
  email: string;
  tipo_persona: TipoPersona;
  nombre_mostrar: string;
  nombres: string;
  apellidos: string;
  nombre_organizacion: string;
  firma_personal: string;
  tipo_documento: TipoDocumento;
  numero_documento: string;
  direccion: DireccionUsuario | null;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  usuario: UsuarioSesion;
}

export interface IniciarRegistroPayload {
  email: string;
  password: string;
  tipo_persona: TipoPersona;
  tipo_documento_id: string;
  numero_documento: string;
  nombres?: string;
  apellidos?: string;
  nombre_organizacion?: string;
  firma_personal?: string;
  direccion: {
    parroquia_id: string;
    detalle: string;
  };
}