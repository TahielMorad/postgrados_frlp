import { apiFetch, queryString } from "../../../shared/api/client";
import type {
  AlertaSemaforo,
  EstudianteSinTrabajo,
  TrabajoFinal,
  TrabajoFinalForm,
} from "../types/graduacion";

export function fetchTrabajosFinales(
  signal?: AbortSignal,
): Promise<TrabajoFinal[]> {
  return apiFetch<TrabajoFinal[]>("/trabajos-finales", { signal });
}

export function fetchEstudiantesSinTrabajo(
  signal?: AbortSignal,
): Promise<EstudianteSinTrabajo[]> {
  return apiFetch<EstudianteSinTrabajo[]>("/trabajos-finales/estudiantes", {
    signal,
  });
}

export function crearTrabajoFinal(
  datos: TrabajoFinalForm & { legajoId: string },
): Promise<TrabajoFinal> {
  return apiFetch<TrabajoFinal>("/trabajos-finales", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function actualizarTrabajoFinal(
  id: string,
  datos: TrabajoFinalForm,
): Promise<TrabajoFinal> {
  return apiFetch<TrabajoFinal>(`/trabajos-finales/${id}`, {
    method: "PUT",
    body: JSON.stringify(datos),
  });
}

export function registrarAvance(
  id: string,
  descripcion: string,
  fecha?: string,
): Promise<TrabajoFinal> {
  return apiFetch<TrabajoFinal>(`/trabajos-finales/${id}/avances`, {
    method: "POST",
    body: JSON.stringify({ descripcion, fecha: fecha || null }),
  });
}

export function fetchAlertas(
  nivel: "" | "ROJO" | "AMARILLO",
  signal?: AbortSignal,
): Promise<AlertaSemaforo[]> {
  return apiFetch<AlertaSemaforo[]>(
    `/semaforo/alertas${queryString({ nivel })}`,
    {
      signal,
    },
  );
}

export function asignarVerde(legajoId: string, comentario: string) {
  return apiFetch<{ id: string; semaforo: string; estado: string }>(
    `/semaforo/${legajoId}/verde`,
    {
      method: "PATCH",
      body: JSON.stringify({ comentario: comentario || null }),
    },
  );
}

export function recalcularSemaforo() {
  return apiFetch<{ evaluados: number; cambios: number; nuevosRojos: number }>(
    "/semaforo/recalcular",
    { method: "POST" },
  );
}
