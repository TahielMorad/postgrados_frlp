import { apiFetch } from "../../../shared/api/client";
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
const CLAVE_BORRADOR = "borrador_token";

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

export interface BorradorGuardado {
  mensaje: string;
  /** false: no se usó un enlace válido y el enlace se envió por email. */
  actualizado: boolean;
}

/** Sin token, el backend no pisa borradores: envía el enlace al correo. */
export function guardarBorradorApi(
  email: string,
  datos: Partial<InscripcionFormData>,
  token: string | null,
): Promise<BorradorGuardado> {
  return apiFetch<BorradorGuardado>("/inscripciones/borrador", {
    method: "PUT",
    body: JSON.stringify({ email, datos }),
    borradorToken: token,
  });
}

/** El borrador solo se recupera con el token del enlace que llegó por email. */
export function recuperarBorradorApi(
  token: string,
): Promise<{ email: string; datos: Partial<InscripcionFormData> }> {
  return apiFetch("/inscripciones/borrador", { borradorToken: token });
}

/** Pide un enlace de acceso nuevo; la respuesta es la misma exista o no. */
export function recuperarAccesoApi(
  email: string,
  numeroDocumento: string,
): Promise<{ mensaje: string }> {
  return apiFetch("/inscripciones/recuperar-acceso", {
    method: "POST",
    body: JSON.stringify({ email, numeroDocumento }),
  });
}

export function guardarTokenBorrador(token: string | null): void {
  try {
    if (token) localStorage.setItem(CLAVE_BORRADOR, token);
    else localStorage.removeItem(CLAVE_BORRADOR);
  } catch {
    // Sin storage: el aspirante vuelve a abrir el enlace del email.
  }
}

export function leerTokenBorrador(): string | null {
  try {
    return localStorage.getItem(CLAVE_BORRADOR);
  } catch {
    return null;
  }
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
