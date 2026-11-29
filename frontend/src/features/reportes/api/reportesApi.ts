import { apiFetch, descargarArchivo } from "../../../shared/api/client";

export interface MetricaCohorte {
  id: string;
  nombre: string;
  anio: number;
  inscriptos: number;
  matriculados: number;
  activos: number;
  graduados: number;
  bajas: number;
  retencion: number | null;
  desgranamiento: number | null;
}

export interface Dashboard {
  cohortes: MetricaCohorte[];
  totales: {
    inscriptos: number;
    activos: number;
    graduados: number;
    bajas: number;
    enRiesgo: number;
    retencion: number | null;
    tiempoPromedioGraduacionDias: number | null;
  };
  semaforo: Record<"VERDE" | "AMARILLO" | "ROJO", number>;
  distribucionEstados: Record<string, number>;
  estudiantesEnRiesgo: {
    id: string;
    nombre: string;
    numeroLegajo: string | null;
    cohorte: string | null;
    carrera: string | null;
  }[];
}

export interface Notificacion {
  id: string;
  tipo: string;
  destinatario: string;
  asunto: string;
  cuerpo: string | null;
  estado: string;
  fecha: string | null;
}

export interface Tarea {
  nombre: string;
  descripcion: string;
}

export function fetchDashboard(signal?: AbortSignal): Promise<Dashboard> {
  return apiFetch<Dashboard>("/reportes/dashboard", { signal });
}

export function exportarEstadisticas(): Promise<void> {
  const fecha = new Date().toISOString().slice(0, 10);
  return descargarArchivo(
    "/reportes/dashboard.xlsx",
    `estadisticas-${fecha}.xlsx`,
  );
}

export function fetchNotificaciones(
  signal?: AbortSignal,
): Promise<Notificacion[]> {
  return apiFetch<Notificacion[]>("/sistema/notificaciones?limite=100", {
    signal,
  });
}

export function fetchTareas(signal?: AbortSignal): Promise<Tarea[]> {
  return apiFetch<Tarea[]>("/sistema/jobs", { signal });
}

export function ejecutarTarea(
  nombre: string,
): Promise<{ tarea: string; resultado: Record<string, number> }> {
  return apiFetch(`/sistema/jobs/${nombre}/run`, { method: "POST" });
}

export interface ConfiguracionEmail {
  backend: string;
  servidor: string;
  remitente: string;
  tls: boolean;
  autenticado: boolean;
}

export function fetchConfiguracionEmail(
  signal?: AbortSignal,
): Promise<ConfiguracionEmail> {
  return apiFetch<ConfiguracionEmail>("/sistema/email", { signal });
}

/** Envía un email de prueba (por defecto, al coordinador logueado). */
export function enviarEmailPrueba(
  destinatario?: string,
): Promise<{ destinatario: string; estado: string }> {
  return apiFetch("/sistema/email-prueba", {
    method: "POST",
    body: JSON.stringify({ destinatario: destinatario || null }),
  });
}
