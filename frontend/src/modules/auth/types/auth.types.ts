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
    puede_autogestion_ejecutiva?: boolean;
    solo_lectura_auditoria?: boolean;
    es_ministro_master?: boolean;
  };
}

export interface UsuarioSesion {
  id?: number;
  uuid: string;
  email: string;
  tipo_persona: TipoPersona;
  rol_contexto?: RolContexto;
  active_scope?: string;
  nombre_mostrar: string;
  nombres: string;
  apellidos: string;
  nombre_organizacion: string;
  firma_personal: string;
  telefono?: string;
  rif?: string;
  fecha_nacimiento?: string | null;
  sexo?: "M" | "F" | "" | null;
  edad?: number | null;
  rango_edad_legal?: string;
  es_adulto_mayor?: boolean;
  identidad_verificada_ocr?: boolean;
  tipo_documento: TipoDocumento;
  numero_documento: string;
  documento_formateado?: string;
  direccion: DireccionUsuario | null;
  es_funcionario?: boolean;
  asignaciones?: AsignacionFuncionario[];
}

export interface AuthResponse {
  usuario: UsuarioSesion;
  access?: string;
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
  fecha_nacimiento?: string | null;
  sexo?: "M" | "F" | "";
  rif?: string;
  identidad_verificada_ocr?: boolean;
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
