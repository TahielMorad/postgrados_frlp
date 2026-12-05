// Por defecto se usa una ruta relativa para que las requests pasen por el
// proxy de Vite (`/api` -> backend). Se puede sobrescribir con VITE_API_URL.
export const BASE_URL = import.meta.env.VITE_API_URL || "/api/v1";

export const AUTH_TOKEN_KEY = "auth_token";
export const AUTH_USER_KEY = "posgrados_auth_user";
export const EVENTO_SESION_EXPIRADA = "auth:expirada";
/** El backend exige cambiar la contraseña provisoria (403 CAMBIAR_PASSWORD). */
export const EVENTO_CAMBIAR_PASSWORD = "auth:cambiar-password";

/** Error de la API con el status HTTP y los errores por campo (422). */
export class ApiError extends Error {
  status: number;
  data: unknown;
  campos: Record<string, string>;

  constructor(
    status: number,
    mensaje: string,
    data: unknown,
    campos: Record<string, string> = {},
  ) {
    super(mensaje);
    this.status = status;
    this.data = data;
    this.campos = campos;
  }
}

interface ErrorCampo {
  campo?: string;
  msg?: string;
}

// FastAPI devuelve `detail` como string, como objeto { mensaje, ... } o, en
// errores de validación (422), como lista de { campo, msg }. Los 502/503/504
// los genera el proxy cuando el backend no responde.
function interpretarError(
  status: number,
  data: unknown,
): { mensaje: string; campos: Record<string, string> } {
  const { detail } = (data ?? {}) as { detail?: unknown };
  const campos: Record<string, string> = {};

  if (typeof detail === "string" && detail) {
    return { mensaje: detail, campos };
  }
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const { mensaje } = detail as { mensaje?: unknown };
    if (typeof mensaje === "string") return { mensaje, campos };
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const mensajes = (detail as ErrorCampo[]).map((d) => {
      const msg = typeof d?.msg === "string" ? d.msg : JSON.stringify(d);
      if (d?.campo) campos[d.campo] = msg;
      return msg;
    });
    return { mensaje: mensajes.join(" · "), campos };
  }
  if (status >= 502 && status <= 504) {
    return {
      mensaje:
        "No se pudo conectar con el servidor. Intentá de nuevo en unos segundos.",
      campos,
    };
  }
  if (status === 429) {
    return {
      mensaje: "Hiciste demasiados intentos. Esperá un rato y volvé a probar.",
      campos,
    };
  }
  return { mensaje: `Error inesperado del servidor (HTTP ${status})`, campos };
}

function codigoDe(data: unknown): string | undefined {
  const { detail } = (data ?? {}) as { detail?: unknown };
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const { codigo } = detail as { codigo?: unknown };
    return typeof codigo === "string" ? codigo : undefined;
  }
  return undefined;
}

export interface OpcionesApi extends RequestInit {
  /** Token secreto del aspirante (header X-Legajo-Token). */
  legajoToken?: string | null;
  /** Token del enlace de un borrador del formulario (header X-Borrador-Token). */
  borradorToken?: string | null;
}

function construirHeaders(options: OpcionesApi): Headers {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && options.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  const token = localStorage.getItem(AUTH_TOKEN_KEY);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.legajoToken) headers.set("X-Legajo-Token", options.legajoToken);
  if (options.borradorToken)
    headers.set("X-Borrador-Token", options.borradorToken);
  return headers;
}

async function ejecutar(
  endpoint: string,
  options: OpcionesApi,
): Promise<Response> {
  const {
    legajoToken: _legajoToken,
    borradorToken: _borradorToken,
    ...init
  } = options;
  void _legajoToken;
  void _borradorToken;
  const url = `${BASE_URL}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;

  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: construirHeaders(options),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiError(
      0,
      "No se pudo conectar con el servidor. Revisá tu conexión e intentá de nuevo.",
      null,
    );
  }

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    if (response.status === 401 && localStorage.getItem(AUTH_TOKEN_KEY)) {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem(AUTH_USER_KEY);
      window.dispatchEvent(new Event(EVENTO_SESION_EXPIRADA));
    }
    if (response.status === 403 && codigoDe(data) === "CAMBIAR_PASSWORD") {
      window.dispatchEvent(new Event(EVENTO_CAMBIAR_PASSWORD));
    }
    const { mensaje, campos } = interpretarError(response.status, data);
    throw new ApiError(response.status, mensaje, data, campos);
  }
  return response;
}

export async function apiFetch<T>(
  endpoint: string,
  options: OpcionesApi = {},
): Promise<T> {
  const response = await ejecutar(endpoint, options);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function apiBlob(
  endpoint: string,
  options: OpcionesApi = {},
): Promise<Blob> {
  const response = await ejecutar(endpoint, options);
  return response.blob();
}

/** Descarga un archivo autenticado (ej. Excel) y lo guarda con `nombre`. */
export async function descargarArchivo(
  endpoint: string,
  nombre: string,
): Promise<void> {
  const blob = await apiBlob(endpoint);
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombre;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function mensajeDe(error: unknown, porDefecto: string): string {
  return error instanceof Error && error.message ? error.message : porDefecto;
}

export function queryString(
  params: Record<string, string | number | undefined | null>,
): string {
  const query = new URLSearchParams();
  for (const [clave, valor] of Object.entries(params)) {
    if (valor !== undefined && valor !== null && valor !== "") {
      query.append(clave, String(valor));
    }
  }
  const texto = query.toString();
  return texto ? `?${texto}` : "";
}
