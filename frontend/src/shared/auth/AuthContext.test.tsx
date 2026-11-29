import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router";
import {
  AUTH_TOKEN_KEY,
  AUTH_USER_KEY,
  EVENTO_CAMBIAR_PASSWORD,
} from "../api/client";
import type { UsuarioAuth } from "../api/types";
import {
  AuthProvider,
  RUTA_CAMBIAR_PASSWORD,
  rutaTrasLogin,
  useAuth,
} from "./AuthContext";
import { ProtectedRoute } from "./ProtectedRoute";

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

const alumno: UsuarioAuth = {
  id: "2",
  email: "alumno@x.com",
  nombre: "Alumno",
  rol: "ALUMNO",
  legajoId: "leg-1",
};

describe("rutaTrasLogin", () => {
  it("lleva al alumno a su trabajo final", () => {
    expect(rutaTrasLogin(alumno)).toBe("/alumno/trabajo-final");
  });

  it("con contraseña provisoria obliga a cambiarla primero", () => {
    expect(
      rutaTrasLogin({ ...alumno, debeCambiarPassword: true }, "/otra"),
    ).toBe(RUTA_CAMBIAR_PASSWORD);
  });
});

describe("ProtectedRoute", () => {
  function renderizar() {
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/alumno/trabajo-final"]}>
          <Routes>
            <Route
              path="/alumno/trabajo-final"
              element={
                <ProtectedRoute rolesPermitidos={["ALUMNO"]}>
                  <p>Mi trabajo final</p>
                </ProtectedRoute>
              }
            />
            <Route path={RUTA_CAMBIAR_PASSWORD} element={<p>Cambiar</p>} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>,
    );
  }

  it("ya no existe el superusuario ADMIN", () => {
    guardarSesion("ADMIN", "token-admin");
    renderizar();
    expect(screen.getByText("Acceso restringido")).toBeTruthy();
  });

  it("redirige a cambiar la contraseña cuando el backend lo exige", () => {
    guardarSesion("ALUMNO", "token-alumno");
    renderizar();
    expect(screen.getByText("Mi trabajo final")).toBeTruthy();

    act(() => {
      window.dispatchEvent(new Event(EVENTO_CAMBIAR_PASSWORD));
    });
    expect(screen.getByText("Cambiar")).toBeTruthy();
  });
});
