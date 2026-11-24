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
