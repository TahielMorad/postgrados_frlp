import type { NivelSemaforo } from "../../legajos/types/legajo";

export type TipoTrabajo = "TFI" | "TESIS";

export interface TrabajoFinal {
  id: string;
  legajoId: string;
  estudiante: string | null;
  numeroLegajo: string | null;
  carrera: string | null;
  tipo: TipoTrabajo;
  titulo: string;
  director: string | null;
  codirector: string | null;
  fechaAprobacionCpr: string | null;
  numeroResolucion: string | null;
  fechaUltimoAvance: string | null;
  descripcionUltimoAvance: string | null;
  actualizadoPor: string | null;
  /** Cantidad de versiones subidas por el alumno. */
  entregas: number;
  ultimaEntrega: EntregaTrabajoFinal | null;
}

export type EstadoEntrega = "EN_CORRECCION" | "OBSERVADA" | "APROBADA";

export interface EntregaTrabajoFinal {
  id: string;
  version: number;
  estado: EstadoEntrega;
  nombreOriginal: string | null;
  tamanioBytes: number | null;
  comentarioAlumno: string | null;
  fechaSubida: string | null;
  devolucionCpr: string | null;
  corregidoPor: string | null;
  fechaCorreccion: string | null;
  tieneCorreccionPdf: boolean;
  nombreCorreccion: string | null;
}

/** Vista del alumno: su trabajo final, sus entregas y si puede subir otra. */
export interface MiTrabajoFinal {
  legajo: {
    numeroLegajo: string | null;
    estado: string;
    carrera: string | null;
  };
  trabajoFinal: {
    id: string;
    tipo: TipoTrabajo;
    titulo: string;
    director: string | null;
    codirector: string | null;
    fechaAprobacionCpr: string | null;
    numeroResolucion: string | null;
  } | null;
  entregas: EntregaTrabajoFinal[];
  puedeEntregar: boolean;
  motivoNoPuedeEntregar: string | null;
}

export interface TrabajoFinalForm {
  tipo: TipoTrabajo;
  titulo: string;
  director: string | null;
  codirector: string | null;
  fechaAprobacionCpr: string | null;
  numeroResolucion: string | null;
}

export interface EstudianteSinTrabajo {
  id: string;
  nombre: string;
  numeroLegajo: string | null;
  carrera: string | null;
  tipoCarrera: string | null;
}

export interface AlertaSemaforo {
  id: string;
  nombre: string;
  numeroLegajo: string | null;
  email: string;
  estado: string;
  semaforo: NivelSemaforo;
  carrera: string | null;
  tipoCarrera: string | null;
  cohorte: string | null;
  porcentajeTiempo: number | null;
  seminariosAdeudados: number | null;
  tieneTrabajoFinal: boolean;
  tieneDirector: boolean;
  tieneFechaCpr: boolean;
  actualizado: string | null;
}
