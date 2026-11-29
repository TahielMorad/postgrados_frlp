export type EstadoLegajo =
  | "BORRADOR"
  | "PENDIENTE"
  | "EN_REVISION"
  | "OBSERVADO"
  | "COMPLETADO"
  | "RECHAZADO"
  | "ACTIVO"
  | "VENCIDO"
  | "GRADUADO"
  | "EN_RIESGO"
  | "BAJA";

export type NivelSemaforo = "VERDE" | "AMARILLO" | "ROJO";

export type RolWorkflow = "ASPIRANTE" | "COORDINADOR" | "SISTEMA";

export interface EstadoLegajoConfig {
  nombre: string;
  descripcion: string;
  className: string;
}

/** Transición tal como la devuelve el backend (fuente de verdad). */
export interface TransicionLegajo {
  accion: string;
  nombre: string;
  desde: EstadoLegajo;
  hacia: EstadoLegajo;
  rol: RolWorkflow;
  requiereComentario: boolean;
  automatica: boolean;
}

export interface LegajoListado {
  id: string;
  numeroLegajo: string | null;
  numeroSeguimiento: string | null;
  apellido: string;
  nombre: string;
  email: string;
  dni: string;
  estado: EstadoLegajo;
  cohorte: string | null;
  cohorteId: string | null;
  carrera: string | null;
  carreraId: string | null;
  tipoCarrera: string | null;
  tieneBeca: boolean;
  semaforo: NivelSemaforo;
  fechaInscripcion: string;
}

export interface PaginaLegajos {
  items: LegajoListado[];
  total: number;
  pagina: number;
  tamanio: number;
}

export interface DocumentoLegajo {
  id: string;
  tipo: string;
  nombre: string;
  nombreOriginal: string | null;
  tamanioBytes: number | null;
  checksumSha256: string | null;
  fechaSubida: string | null;
}

export interface DocumentoFaltante {
  tipo: string;
  nombre: string;
  mensaje: string;
}

export interface EventoHistorial {
  estadoAnterior: EstadoLegajo | null;
  estadoNuevo: EstadoLegajo;
  comentario: string | null;
  usuario: string | null;
  fecha: string | null;
}

export interface LegajoDetalle extends LegajoListado {
  tipoDocumento: string | null;
  nacionalidad: string | null;
  emailAlternativo: string | null;
  telefonoMovil: string | null;
  telefonoFijo: string | null;
  domicilio: string | null;
  ciudad: string | null;
  provincia: string | null;
  pais: string | null;
  tituloGrado: string | null;
  tituloPosgrado: string | null;
  carreraSecundaria: string | null;
  medioConocimiento: string | null;
  motivacion: string | null;
  tipoBeca: string | null;
  fechaCompletado: string | null;
  fechaInicioCursada: string | null;
  fechaGraduacion: string | null;
  semaforoManual: boolean;
  documentos: DocumentoLegajo[];
  faltantes: DocumentoFaltante[];
  historial: EventoHistorial[];
  trabajoFinal: {
    tipo: string;
    titulo: string;
    director: string | null;
    codirector: string | null;
    fechaAprobacionCpr: string | null;
    numeroResolucion: string | null;
  } | null;
  transiciones: TransicionLegajo[];
  /** Cuenta de usuario ALUMNO (se crea al aprobar el legajo). */
  cuentaAlumno: {
    email: string;
    activa: boolean;
    debeCambiarPassword: boolean;
  } | null;
  puedeEnviarCredenciales: boolean;
}

export type FiltroBeca = "" | "SI" | "NO";

export interface FiltrosLegajo {
  busqueda: string;
  estado: EstadoLegajo | "";
  cohorte: string; // id
  carrera: string; // id
  beca: FiltroBeca;
  semaforo: NivelSemaforo | "";
}
