export type Rol = "COORDINADOR" | "DOCENTE" | "CPR" | "ADMIN";

export interface UsuarioAuth {
  id: string;
  email: string;
  nombre: string;
  rol: Rol;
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
