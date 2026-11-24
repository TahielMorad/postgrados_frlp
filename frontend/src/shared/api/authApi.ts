import { apiFetch } from "./client";
import type { LoginResponse } from "./types";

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
