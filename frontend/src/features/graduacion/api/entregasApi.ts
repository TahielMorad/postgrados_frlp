import { apiBlob, apiFetch } from "../../../shared/api/client";
import type { EntregaTrabajoFinal, MiTrabajoFinal } from "../types/graduacion";

// ── Alumno ─────────────────────────────────────────────────────────────────

export function fetchMiTrabajoFinal(
  signal?: AbortSignal,
): Promise<MiTrabajoFinal> {
  return apiFetch<MiTrabajoFinal>("/alumno/trabajo-final", { signal });
}

export function subirEntrega(
  archivo: File,
  comentario: string,
): Promise<EntregaTrabajoFinal & { mensaje: string }> {
  const datos = new FormData();
  datos.append("file", archivo);
  if (comentario.trim()) datos.append("comentario", comentario.trim());
  return apiFetch("/alumno/trabajo-final/entregas", {
    method: "POST",
    body: datos,
  });
}

// ── CPR / Coordinación ─────────────────────────────────────────────────────

export function fetchEntregas(
  trabajoId: string,
  signal?: AbortSignal,
): Promise<EntregaTrabajoFinal[]> {
  return apiFetch<EntregaTrabajoFinal[]>(
    `/trabajos-finales/${trabajoId}/entregas`,
    { signal },
  );
}

export function corregirEntrega(
  entregaId: string,
  estado: "OBSERVADA" | "APROBADA",
  devolucion: string,
  archivo: File | null,
): Promise<EntregaTrabajoFinal> {
  const datos = new FormData();
  datos.append("estado", estado);
  if (devolucion.trim()) datos.append("devolucion", devolucion.trim());
  if (archivo) datos.append("file", archivo);
  return apiFetch<EntregaTrabajoFinal>(
    `/trabajos-finales/entregas/${entregaId}/correccion`,
    { method: "PATCH", body: datos },
  );
}

// ── Descarga (endpoint autenticado, NFR-S02) ───────────────────────────────

export function descargarEntrega(
  entregaId: string,
  cual: "archivo" | "correccion",
): Promise<Blob> {
  return apiBlob(`/entregas/${entregaId}/${cual}`);
}
