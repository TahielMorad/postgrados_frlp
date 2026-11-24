import { apiFetch, queryString } from "../../../shared/api/client";
import type { Carrera } from "../../../shared/api/types";
import type { InscripcionFormData } from "../schemas/inscripcionSchema";

export interface OpcionesInscripcion {
  carreras: Carrera[];
  mediosConocimiento: string[];
  cohorteAbierta: { id: string; nombre: string } | null;
}

export interface PreinscripcionCreada {
  id: string;
  token: string;
  numeroSeguimiento: string;
  mensaje: string;
}

export interface InscripcionEnCurso {
  id: string;
  token: string;
  numeroSeguimiento?: string;
}

const CLAVE_INSCRIPCION = "inscripcion_actual";

export function fetchOpciones(
  signal?: AbortSignal,
): Promise<OpcionesInscripcion> {
  return apiFetch<OpcionesInscripcion>("/inscripciones/opciones", { signal });
}

export function crearPreinscripcion(
  datos: InscripcionFormData,
): Promise<PreinscripcionCreada> {
  return apiFetch<PreinscripcionCreada>("/legajos", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function guardarBorradorApi(
  email: string,
  datos: Partial<InscripcionFormData>,
): Promise<{ mensaje: string }> {
  return apiFetch("/inscripciones/borrador", {
    method: "PUT",
    body: JSON.stringify({ email, datos }),
  });
}

export function recuperarBorradorApi(
  email: string,
): Promise<{ email: string; datos: Partial<InscripcionFormData> }> {
  return apiFetch(`/inscripciones/borrador${queryString({ email })}`);
}

/** El id + token del legajo en curso se guardan para continuar la carga. */
export function guardarInscripcionEnCurso(datos: InscripcionEnCurso): void {
  try {
    localStorage.setItem(CLAVE_INSCRIPCION, JSON.stringify(datos));
  } catch {
    // Sin storage: el aspirante igual recibe el link por email.
  }
}

export function leerInscripcionEnCurso(): InscripcionEnCurso | null {
  try {
    const valor = localStorage.getItem(CLAVE_INSCRIPCION);
    return valor ? (JSON.parse(valor) as InscripcionEnCurso) : null;
  } catch {
    return null;
  }
}
