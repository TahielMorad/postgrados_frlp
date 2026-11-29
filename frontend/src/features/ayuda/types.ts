import type { Rol } from "../../shared/api/types";

/** PUBLICO: aspirantes sin cuenta. TODOS: cualquier persona. */
export type RolAyuda = Rol | "PUBLICO" | "TODOS";

export interface CategoriaAyuda {
  id: string;
  titulo: string;
}

export interface PreguntaAyuda {
  id: string;
  categoria: string;
  roles: RolAyuda[];
  pregunta: string;
  /** Párrafos. Admiten **negrita**; no se interpreta HTML. */
  respuesta: string[];
  /** Mostrar la respuesta como pasos numerados. */
  pasos?: boolean;
  /** Mostrar la respuesta como lista con viñetas. */
  lista?: boolean;
  /** Pantalla del sistema relacionada. */
  ver?: string;
}

export interface ContenidoAyuda {
  actualizado: string;
  categorias: CategoriaAyuda[];
  preguntas: PreguntaAyuda[];
}
