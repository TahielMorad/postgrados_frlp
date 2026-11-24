export interface UsuarioResumen {
  id: string;
  nombre: string;
  email: string;
}

export interface Seminario {
  id: string;
  nombre: string;
  codigo: string | null;
  horasCatedra: number | null;
  obligatorio: boolean;
  carreraId: string;
  carrera: string | null;
  cohorteId: string;
  cohorte: string | null;
  docente: UsuarioResumen | null;
  fechaInicio: string | null;
  fechaFin: string | null;
  fechaLimiteActas: string | null;
  inscriptos: number;
  linkAcceso?: string;
}

export interface SeminarioForm {
  nombre: string;
  codigo: string | null;
  horasCatedra: number | null;
  carreraId: string;
  cohorteId: string;
  docenteId: string | null;
  obligatorio: boolean;
  fechaInicio: string | null;
  fechaFin: string | null;
  fechaLimiteActas: string | null;
}

export interface ClaseResumen {
  id: string;
  fecha: string;
}

export type EstadoCursada = "CURSANDO" | "APROBADO" | "DESAPROBADO";

export interface FilaPlanilla {
  legajoId: string;
  nombre: string;
  apellido: string;
  numeroLegajo: string | null;
  asistencias: Record<string, boolean>;
  presentes: number;
  porcentaje: number | null;
  nota: number | null;
  estado: EstadoCursada;
}

export interface Planilla {
  seminario: Seminario;
  clases: ClaseResumen[];
  clasesDictadas: number;
  estudiantes: FilaPlanilla[];
}

export interface ResultadoAsistencia {
  legajoId: string;
  claseId: string;
  presente: boolean;
  presentes: number;
  clasesDictadas: number;
  porcentaje: number | null;
  estado: EstadoCursada;
}

export interface ResultadoNota {
  legajoId: string;
  nota: number | null;
  porcentaje: number | null;
  estado: EstadoCursada;
  motivo: string | null;
}
