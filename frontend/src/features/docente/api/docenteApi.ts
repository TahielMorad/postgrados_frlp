import { apiFetch } from "../../../shared/api/client";
import type {
  ClaseResumen,
  Planilla,
  ResultadoAsistencia,
  ResultadoNota,
  Seminario,
  SeminarioForm,
  UsuarioResumen,
} from "../types/docente";

export function fetchSeminarios(signal?: AbortSignal): Promise<Seminario[]> {
  return apiFetch<Seminario[]>("/seminarios", { signal });
}

export function fetchDocentes(signal?: AbortSignal): Promise<UsuarioResumen[]> {
  return apiFetch<UsuarioResumen[]>("/seminarios/docentes", { signal });
}

export function crearSeminario(datos: SeminarioForm): Promise<Seminario> {
  return apiFetch<Seminario>("/seminarios", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function actualizarSeminario(
  id: string,
  datos: SeminarioForm,
): Promise<Seminario> {
  return apiFetch<Seminario>(`/seminarios/${id}`, {
    method: "PUT",
    body: JSON.stringify(datos),
  });
}

export function regenerarLink(id: string): Promise<{ linkAcceso: string }> {
  return apiFetch(`/seminarios/${id}/regenerar-link`, { method: "POST" });
}

export function fetchPlanilla(
  seminarioId: string,
  signal?: AbortSignal,
): Promise<Planilla> {
  return apiFetch<Planilla>(`/seminarios/${seminarioId}/planilla`, { signal });
}

export function registrarClase(
  seminarioId: string,
  fecha?: string,
): Promise<ClaseResumen> {
  return apiFetch<ClaseResumen>(`/seminarios/${seminarioId}/clases`, {
    method: "POST",
    body: JSON.stringify(fecha ? { fecha } : {}),
  });
}

export function cambiarFechaClase(
  claseId: string,
  fecha: string,
): Promise<ClaseResumen> {
  return apiFetch<ClaseResumen>(`/clases/${claseId}`, {
    method: "PATCH",
    body: JSON.stringify({ fecha }),
  });
}

export function eliminarClase(claseId: string): Promise<void> {
  return apiFetch<void>(`/clases/${claseId}`, { method: "DELETE" });
}

export function marcarAsistencia(
  claseId: string,
  legajoId: string,
  presente: boolean,
): Promise<ResultadoAsistencia> {
  return apiFetch<ResultadoAsistencia>(
    `/clases/${claseId}/asistencias/${legajoId}`,
    { method: "PUT", body: JSON.stringify({ presente }) },
  );
}

export function cargarNota(
  seminarioId: string,
  legajoId: string,
  nota: string,
): Promise<ResultadoNota> {
  return apiFetch<ResultadoNota>(
    `/seminarios/${seminarioId}/calificaciones/${legajoId}`,
    { method: "PUT", body: JSON.stringify({ nota: nota.trim() || null }) },
  );
}
