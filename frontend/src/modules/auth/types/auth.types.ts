export type TipoPersona = "NATURAL" | "ORGANIZACION";
export type RolContexto = "CIUDADANO" | "ORGANIZACION" | "FUNCIONARIO";

export interface TipoDocumento {
  id: string;
  codigo: string;
  nombre: string;
  regex_validacion?: string;
  aplica_a?: "NATURAL" | "ORGANIZACION" | "AMBOS";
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
  punto_referencia?: string;
}

export interface AsignacionFuncionario {
  id: string;
  codigo_empleado: string;
  institucion: {
    id: string;
    siglas: string;
    nombre: string;
    tipo_entidad: {
      id: string;
      codigo: string;
      nombre: string;
    };
  };
  sede: {
    id: string;
    nombre: string;
    municipio: string;
    estado: string;
  } | null;
  rol: {
    id: string;
    codigo: string;
    nombre: string;
    puede_aprobar_docs: boolean;
    puede_emitir_resolucion: boolean;
    puede_versionar_tramites: boolean;
  };
}

export interface UsuarioSesion {
  uuid: string;
  email: string;
  tipo_persona: TipoPersona;
  rol_contexto?: RolContexto;
  nombre_mostrar: string;
  nombres: string;
  apellidos: string;
  nombre_organizacion: string;
  firma_personal: string;
  telefono?: string;
  tipo_documento: TipoDocumento;
  numero_documento: string;
  direccion: DireccionUsuario | null;
  es_funcionario?: boolean;
  asignaciones?: AsignacionFuncionario[];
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
  telefono?: string;
  nombres?: string;
  apellidos?: string;
  nombre_organizacion?: string;
  firma_personal?: string;
  direccion?: {
    parroquia_id: string;
    detalle: string;
    punto_referencia?: string;
  } | null;
}

export interface ActualizarDireccionPayload {
  parroquia_id: string;
  detalle: string;
  punto_referencia?: string;
}
