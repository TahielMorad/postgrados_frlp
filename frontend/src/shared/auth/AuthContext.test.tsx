import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { AUTH_TOKEN_KEY, AUTH_USER_KEY } from "../api/client";
import { AuthProvider, useAuth } from "./AuthContext";

function MostrarRol() {
  const { usuario, token } = useAuth();
  return (
    <p>
      {usuario?.rol ?? "sin sesión"}|{token ?? "sin token"}
    </p>
  );
}

function guardarSesion(rol: string, token: string) {
  localStorage.setItem(
    AUTH_USER_KEY,
    JSON.stringify({ id: "1", email: "x@x.com", nombre: "X", rol }),
  );
  localStorage.setItem(AUTH_TOKEN_KEY, token);
}

afterEach(() => {
  cleanup();
  localStorage.clear();
});

describe("AuthProvider", () => {
  it("se actualiza cuando otra pestaña cambia la sesión", () => {
    guardarSesion("COORDINADOR", "token-coord");
    render(
      <AuthProvider>
        <MostrarRol />
      </AuthProvider>,
    );
    expect(screen.getByText("COORDINADOR|token-coord")).toBeTruthy();

    // Otra pestaña abre el link de un docente: el navegador dispara "storage" acá.
    act(() => {
      guardarSesion("DOCENTE", "token-docente");
      window.dispatchEvent(
        new StorageEvent("storage", { key: AUTH_TOKEN_KEY }),
      );
    });
    expect(screen.getByText("DOCENTE|token-docente")).toBeTruthy();

    // Otra pestaña cierra la sesión.
    act(() => {
      localStorage.clear();
      window.dispatchEvent(new StorageEvent("storage", { key: null }));
    });
    expect(screen.getByText("sin sesión|sin token")).toBeTruthy();
  });
});
