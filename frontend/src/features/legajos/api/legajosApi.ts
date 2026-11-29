import {
  apiFetch,
  descargarArchivo,
  queryString,
} from "../../../shared/api/client";
import type { Carrera } from "../../../shared/api/types";
import type {
  EstadoLegajo,
  FiltrosLegajo,
  LegajoDetalle,
  LegajoListado,
  PaginaLegajos,
  TransicionLegajo,
} from "../types/legajo";

function paramsFiltros(filtros: FiltrosLegajo) {
  return {
    busqueda: filtros.busqueda.trim(),
    estado: filtros.estado,
    cohorte: filtros.cohorte,
    carrera: filtros.carrera,
    beca: filtros.beca,
    semaforo: filtros.semaforo,
  };
}

export function fetchLegajos(
  filtros: FiltrosLegajo,
  pagina: number,
  tamanio: number,
  signal?: AbortSignal,
): Promise<PaginaLegajos> {
  return apiFetch<PaginaLegajos>(
    `/legajos${queryString({ ...paramsFiltros(filtros), pagina, tamanio })}`,
    { signal },
  );
}

export function fetchLegajo(
  id: string,
  signal?: AbortSignal,
): Promise<LegajoDetalle> {
  return apiFetch<LegajoDetalle>(`/legajos/${id}`, { signal });
}

export function fetchTransiciones(id: string): Promise<TransicionLegajo[]> {
  return apiFetch<TransicionLegajo[]>(`/legajos/${id}/transiciones`);
}

export function fetchTablaWorkflow(
  signal?: AbortSignal,
): Promise<TransicionLegajo[]> {
  return apiFetch<TransicionLegajo[]>("/legajos/workflow/transiciones", {
    signal,
  });
}

export function cambiarEstadoLegajo(
  id: string,
  estado: EstadoLegajo,
  comentario?: string,
): Promise<LegajoListado> {
  return apiFetch<LegajoListado>(`/legajos/${id}/estado`, {
    method: "PATCH",
    body: JSON.stringify({ estado, comentario: comentario || null }),
  });
}

export function exportarLegajosExcel(filtros: FiltrosLegajo): Promise<void> {
  const fecha = new Date().toISOString().slice(0, 10);
  return descargarArchivo(
    `/reportes/legajos.xlsx${queryString(paramsFiltros(filtros))}`,
    `legajos-${fecha}.xlsx`,
  );
}

export function fetchCarreras(signal?: AbortSignal): Promise<Carrera[]> {
  return apiFetch<Carrera[]>("/carreras", { signal });
}

/** Nueva contraseña provisoria para la cuenta ALUMNO, enviada por email. */
export function reenviarCredencialesAlumno(
  id: string,
): Promise<{ mensaje: string }> {
  return apiFetch<{ mensaje: string }>(`/legajos/${id}/acceso-alumno`, {
    method: "POST",
  });
}
