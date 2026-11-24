import { describe, expect, it } from "vitest";
import { rutaInicioPorRol } from "../auth/AuthContext";
import { formatearFecha, formatearPorcentaje } from "./formato";

describe("formato", () => {
  it("formatea fechas ISO sin correr el día por zona horaria", () => {
    expect(formatearFecha("2026-04-01")).toBe("01/04/2026");
    expect(formatearFecha(null)).toBe("—");
  });

  it("formatea porcentajes", () => {
    expect(formatearPorcentaje(70)).toBe("70%");
    expect(formatearPorcentaje(null)).toBe("—");
  });

  it("redirige cada rol a su sección", () => {
    expect(rutaInicioPorRol("DOCENTE")).toBe("/docente");
    expect(rutaInicioPorRol("CPR")).toBe("/cpr/trabajos-finales");
    expect(rutaInicioPorRol("COORDINADOR")).toBe("/coordinador/legajos");
  });
});
