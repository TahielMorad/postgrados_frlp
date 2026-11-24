import { apiFetch } from "../../../shared/api/client";
import type { Cohorte } from "../types/cohorte";

export function fetchCohortes(signal?: AbortSignal): Promise<Cohorte[]> {
  return apiFetch<Cohorte[]>("/cohortes", { signal });
}

/** BR-009: solo el coordinador abre o cierra la inscripción. */
export function cambiarInscripcion(
  cohorteId: string,
  abierta: boolean,
): Promise<Cohorte> {
  return apiFetch<Cohorte>(`/cohortes/${cohorteId}/inscripcion`, {
    method: "PATCH",
    body: JSON.stringify({ abierta }),
  });
}

export function crearCohorte(datos: {
  anio: number;
  nombre: string;
  numero: number;
  fecha_inicio: string | null;
}): Promise<Cohorte> {
  return apiFetch<Cohorte>("/cohortes", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}
