import type { Rol } from "../../../shared/api/types";
import type { PreguntaAyuda } from "../types";

/** Minúsculas y sin tildes, para buscar "contrasena" y encontrar "contraseña". */
export function normalizar(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

export interface FiltroAyuda {
  /** Rol del usuario logueado; null si no inició sesión (aspirante). */
  rol: Rol | null;
  /** Mostrar las preguntas de todos los roles. */
  todosLosRoles?: boolean;
  busqueda?: string;
  categoria?: string | null;
}

export function correspondeAlRol(p: PreguntaAyuda, rol: Rol | null): boolean {
  if (p.roles.includes("TODOS")) return true;
  return rol ? p.roles.includes(rol) : p.roles.includes("PUBLICO");
}

export function filtrarPreguntas(
  preguntas: PreguntaAyuda[],
  { rol, todosLosRoles = false, busqueda = "", categoria = null }: FiltroAyuda,
): PreguntaAyuda[] {
  const terminos = normalizar(busqueda).split(/\s+/).filter(Boolean);
  return preguntas.filter((p) => {
    if (!todosLosRoles && !correspondeAlRol(p, rol)) return false;
    if (categoria && p.categoria !== categoria) return false;
    if (terminos.length === 0) return true;
    const texto = normalizar(`${p.pregunta} ${p.respuesta.join(" ")}`);
    return terminos.every((t) => texto.includes(t));
  });
}
