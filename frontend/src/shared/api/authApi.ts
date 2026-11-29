import { apiFetch } from "./client";
import type { LoginResponse, UsuarioAuth } from "./types";

export function loginApi(
  email: string,
  password: string,
): Promise<LoginResponse> {
  return apiFetch<LoginResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email: email.trim(), password }),
  });
}

/** RF-DOC-001: canjea el link único del docente por una sesión. */
export function accesoDocentePorLinkApi(token: string): Promise<LoginResponse> {
  return apiFetch<LoginResponse>("/auth/docente-link", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

/** Cambio de contraseña (obligatorio con la contraseña provisoria del alumno). */
export function cambiarPasswordApi(
  passwordActual: string,
  passwordNueva: string,
): Promise<UsuarioAuth> {
  return apiFetch<UsuarioAuth>("/auth/cambiar-password", {
    method: "POST",
    body: JSON.stringify({ passwordActual, passwordNueva }),
  });
}
