export type Rol = "COORDINADOR" | "DOCENTE" | "CPR" | "ALUMNO";

export interface UsuarioAuth {
  id: string;
  email: string;
  nombre: string;
  rol: Rol;
  /** Solo ALUMNO: su legajo. */
  legajoId?: string | null;
  /** Contraseña provisoria sin cambiar: se fuerza el cambio antes de seguir. */
  debeCambiarPassword?: boolean;
}

export interface LoginResponse {
  accessToken: string;
  usuario: UsuarioAuth;
  seminarioId?: string | null;
}

export interface Carrera {
  id: string;
  nombre: string;
  tipo: "ESPECIALIZACION" | "MAESTRIA" | "DOCTORADO";
}
