import { describe, expect, it } from "vitest";
import { validarArchivoPdf } from "./validarArchivo";

function archivo(nombre: string, tipo: string, bytes: number): File {
  return new File([new Uint8Array(bytes)], nombre, { type: tipo });
}

describe("validarArchivoPdf (RF-CORE-002, antes de transferir)", () => {
  it("acepta un PDF de 2MB", () => {
    expect(
      validarArchivoPdf(
        archivo("titulo.pdf", "application/pdf", 2 * 1024 * 1024),
      ),
    ).toBeNull();
  });

  it("rechaza un JPG", () => {
    expect(validarArchivoPdf(archivo("foto.jpg", "image/jpeg", 1000))).toBe(
      "Solo se aceptan archivos en formato PDF",
    );
  });

  it("rechaza un PDF de más de 5MB", () => {
    expect(
      validarArchivoPdf(
        archivo("grande.pdf", "application/pdf", 5 * 1024 * 1024 + 1),
      ),
    ).toBe("El archivo es demasiado grande. Máximo permitido: 5MB");
  });
});
