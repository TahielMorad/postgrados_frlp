import type {
  EstadoLegajo,
  EstadoLegajoConfig,
  RolWorkflow,
} from "../types/legajo";

export const estadosLegajo: Record<EstadoLegajo, EstadoLegajoConfig> = {
  BORRADOR: {
    nombre: "Borrador",
    descripcion:
      "La inscripción todavía puede ser completada por el aspirante.",
    className: "border-neutral-300 bg-neutral-100 text-neutral-800",
  },
  PENDIENTE: {
    nombre: "Pendiente",
    descripcion: "La inscripción fue enviada y espera la revisión inicial.",
    className: "border-amber-300 bg-amber-100 text-amber-900",
  },
  EN_REVISION: {
    nombre: "En Revisión",
    descripcion: "El coordinador está evaluando el legajo y sus documentos.",
    className: "border-utn-300 bg-utn-100 text-utn-950",
  },
  OBSERVADO: {
    nombre: "Observado",
    descripcion: "El aspirante debe corregir la observación informada.",
    className: "border-orange-300 bg-orange-100 text-orange-900",
  },
  COMPLETADO: {
    nombre: "Completado",
    descripcion: "La revisión fue aprobada y la vacante está reservada.",
    className: "border-emerald-300 bg-emerald-100 text-emerald-900",
  },
  RECHAZADO: {
    nombre: "Rechazado",
    descripcion: "El coordinador rechazó el legajo durante la revisión.",
    className: "border-red-300 bg-red-100 text-red-900",
  },
  ACTIVO: {
    nombre: "Activo",
    descripcion: "El aspirante fue matriculado como estudiante activo.",
    className: "border-green-300 bg-green-100 text-green-900",
  },
  VENCIDO: {
    nombre: "Vencido",
    descripcion: "La reserva de vacante superó los 30 días sin matrícula.",
    className: "border-rose-300 bg-rose-100 text-rose-900",
  },
  GRADUADO: {
    nombre: "Graduado",
    descripcion: "El estudiante completó las condiciones de graduación.",
    className: "border-violet-300 bg-violet-100 text-violet-900",
  },
  EN_RIESGO: {
    nombre: "En Riesgo",
    descripcion: "El estudiante activo requiere seguimiento académico.",
    className: "border-orange-400 bg-orange-100 text-orange-950",
  },
  BAJA: {
    nombre: "Baja",
    descripcion: "El coordinador dio de baja al estudiante.",
    className: "border-neutral-400 bg-neutral-200 text-neutral-900",
  },
};

export const recorridoPrincipal: EstadoLegajo[] = [
  "BORRADOR",
  "PENDIENTE",
  "EN_REVISION",
  "COMPLETADO",
  "ACTIVO",
  "GRADUADO",
];

export const estadosAlternativos: EstadoLegajo[] = [
  "OBSERVADO",
  "RECHAZADO",
  "VENCIDO",
  "EN_RIESGO",
  "BAJA",
];

export const nombresRol: Record<RolWorkflow, string> = {
  ASPIRANTE: "Aspirante",
  COORDINADOR: "Coordinador",
  SISTEMA: "Sistema",
};
