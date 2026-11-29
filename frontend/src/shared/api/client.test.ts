import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  apiFetch,
  AUTH_TOKEN_KEY,
  EVENTO_CAMBIAR_PASSWORD,
  EVENTO_SESION_EXPIRADA,
  queryString,
} from "./client";

function respuesta(status: number, cuerpo: unknown) {
  return Promise.resolve(
    new Response(JSON.stringify(cuerpo), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

describe("apiFetch", () => {
  beforeEach(() => localStorage.clear());
  afterEach(() => vi.restoreAllMocks());

  it("envía el JWT y el token del aspirante", async () => {
    localStorage.setItem(AUTH_TOKEN_KEY, "jwt-123");
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation(() => respuesta(200, { ok: true }));
    await apiFetch("/x", { legajoToken: "tok" });
    const headers = fetchMock.mock.calls[0][1]?.headers as Headers;
    expect(headers.get("Authorization")).toBe("Bearer jwt-123");
    expect(headers.get("X-Legajo-Token")).toBe("tok");
  });

  it("no hay fallback a datos falsos: un error del backend se propaga", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      respuesta(409, {
        detail:
          "Ya existe una preinscripción con este DNI para la cohorte actual",
      }),
    );
    await expect(apiFetch("/legajos")).rejects.toMatchObject({
      status: 409,
      message:
        "Ya existe una preinscripción con este DNI para la cohorte actual",
    });
  });

  it("mapea los errores 422 por campo", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      respuesta(422, {
        detail: [
          {
            campo: "numeroDocumento",
            msg: "El documento debe tener 7 u 8 dígitos",
          },
        ],
      }),
    );
    const error = (await apiFetch("/legajos").catch((e) => e)) as ApiError;
    expect(error.campos.numeroDocumento).toContain("7 u 8 dígitos");
  });

  it("lee detail.mensaje cuando el backend devuelve un objeto", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      respuesta(422, {
        detail: { mensaje: "Faltan documentos", faltantes: [] },
      }),
    );
    await expect(apiFetch("/x")).rejects.toThrow("Faltan documentos");
  });

  it("un 401 con sesión cierra la sesión", async () => {
    localStorage.setItem(AUTH_TOKEN_KEY, "vencido");
    const listener = vi.fn();
    window.addEventListener(EVENTO_SESION_EXPIRADA, listener);
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      respuesta(401, { detail: "Tu sesión no es válida o expiró." }),
    );
    await expect(apiFetch("/x")).rejects.toBeInstanceOf(ApiError);
    expect(localStorage.getItem(AUTH_TOKEN_KEY)).toBeNull();
    expect(listener).toHaveBeenCalledOnce();
    window.removeEventListener(EVENTO_SESION_EXPIRADA, listener);
  });

  it("un 403 CAMBIAR_PASSWORD avisa que hay que cambiar la contraseña", async () => {
    const listener = vi.fn();
    window.addEventListener(EVENTO_CAMBIAR_PASSWORD, listener);
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      respuesta(403, {
        detail: {
          codigo: "CAMBIAR_PASSWORD",
          mensaje:
            "Antes de continuar tenés que cambiar tu contraseña provisoria.",
        },
      }),
    );
    await expect(apiFetch("/x")).rejects.toThrow("contraseña provisoria");
    expect(listener).toHaveBeenCalledOnce();
    window.removeEventListener(EVENTO_CAMBIAR_PASSWORD, listener);
  });

  it("un 403 común no pide cambiar la contraseña", async () => {
    const listener = vi.fn();
    window.addEventListener(EVENTO_CAMBIAR_PASSWORD, listener);
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      respuesta(403, { detail: "Tu rol no tiene permisos." }),
    );
    await expect(apiFetch("/x")).rejects.toBeInstanceOf(ApiError);
    expect(listener).not.toHaveBeenCalled();
    window.removeEventListener(EVENTO_CAMBIAR_PASSWORD, listener);
  });

  it("informa la falta de conexión", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(
      new TypeError("Failed to fetch"),
    );
    await expect(apiFetch("/x")).rejects.toMatchObject({ status: 0 });
  });
});

describe("queryString", () => {
  it("omite vacíos", () => {
    expect(queryString({ a: "1", b: "", c: undefined, d: 0 })).toBe("?a=1&d=0");
    expect(queryString({ a: "" })).toBe("");
  });
});
