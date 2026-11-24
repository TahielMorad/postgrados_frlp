import { describe, expect, it } from "vitest";
import { inscripcionSchema } from "./inscripcionSchema";

const valido = {
  nombre: "Ana",
  apellido: "Pérez",
  nacionalidad: "Argentina",
  tipoDocumento: "DNI",
  numeroDocumento: "30456789",
  telefonoMovil: "+54 221 4567890",
  telefonoFijo: "",
  emailPrincipal: "ana@example.com",
  emailAlternativo: "ana2@example.com",
  direccion: "Calle 1 100",
  ciudad: "La Plata",
  provincia: "Buenos Aires",
  pais: "Argentina",
  tituloGrado: "Ingeniería",
  tituloPosgrado: "",
  carreras: ["car-1"],
  medioConocimiento: "Redes sociales",
  motivacion: "x".repeat(50),
  solicitaBeca: false,
  porcentajeBeca: "",
};

describe("inscripcionSchema (RF-CORE-001)", () => {
  it("acepta datos válidos", () => {
    expect(inscripcionSchema.safeParse(valido).success).toBe(true);
  });

  it.each([
    ["DNI corto", { numeroDocumento: "123" }],
    ["motivación corta", { motivacion: "corta" }],
    ["tres carreras", { carreras: ["a", "b", "c"] }],
    ["emails iguales", { emailAlternativo: "ana@example.com" }],
    ["beca sin porcentaje", { solicitaBeca: true, porcentajeBeca: "" }],
  ])("rechaza %s", (_, cambio) => {
    expect(inscripcionSchema.safeParse({ ...valido, ...cambio }).success).toBe(
      false,
    );
  });
});
