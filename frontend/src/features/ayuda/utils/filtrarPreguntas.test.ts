import { describe, expect, it } from "vitest";
import contenido from "../data/preguntas.json";
import type { ContenidoAyuda, PreguntaAyuda } from "../types";
import { filtrarPreguntas, normalizar } from "./filtrarPreguntas";

const ayuda = contenido as ContenidoAyuda;

const p = (
  id: string,
  roles: PreguntaAyuda["roles"],
  categoria = "acceso",
  texto = "",
): PreguntaAyuda => ({
  id,
  categoria,
  roles,
  pregunta: `Pregunta ${id} ${texto}`,
  respuesta: ["Respuesta"],
});

const muestra = [
  p("publica", ["PUBLICO"], "inscripcion", "período de inscripción"),
  p("todos", ["TODOS"]),
  p("docente", ["DOCENTE"], "docentes", "planilla"),
  p("alumno", ["ALUMNO"], "alumnos", "contraseña provisoria"),
];

const ids = (lista: PreguntaAyuda[]) => lista.map((x) => x.id);

describe("filtrarPreguntas", () => {
  it("sin sesión muestra las preguntas públicas y las de todos", () => {
    expect(ids(filtrarPreguntas(muestra, { rol: null }))).toEqual([
      "publica",
      "todos",
    ]);
  });

  it("con sesión muestra las de su rol y las de todos", () => {
    expect(ids(filtrarPreguntas(muestra, { rol: "DOCENTE" }))).toEqual([
      "todos",
      "docente",
    ]);
  });

  it("puede mostrar las preguntas de todos los roles", () => {
    expect(
      filtrarPreguntas(muestra, { rol: "DOCENTE", todosLosRoles: true }),
    ).toHaveLength(4);
  });

  it("busca sin distinguir tildes ni mayúsculas", () => {
    expect(
      ids(filtrarPreguntas(muestra, { rol: "ALUMNO", busqueda: "CONTRASENA" })),
    ).toEqual(["alumno"]);
    expect(
      ids(
        filtrarPreguntas(muestra, {
          rol: null,
          busqueda: "periodo inscripcion",
        }),
      ),
    ).toEqual(["publica"]);
  });

  it("combina búsqueda y categoría", () => {
    const r = filtrarPreguntas(muestra, {
      rol: null,
      todosLosRoles: true,
      categoria: "docentes",
    });
    expect(ids(r)).toEqual(["docente"]);
    expect(
      filtrarPreguntas(muestra, {
        rol: null,
        todosLosRoles: true,
        categoria: "docentes",
        busqueda: "beca",
      }),
    ).toEqual([]);
  });

  it("normaliza texto", () => {
    expect(normalizar("Inscripción ÁÉÍÓÚ ñ")).toBe("inscripcion aeiou n");
  });
});

describe("contenido de la ayuda", () => {
  const categorias = new Set(ayuda.categorias.map((c) => c.id));
  const rolesValidos = new Set([
    "PUBLICO",
    "TODOS",
    "COORDINADOR",
    "DOCENTE",
    "CPR",
    "ALUMNO",
  ]);

  it("cada pregunta tiene id único, categoría válida, roles válidos y respuesta", () => {
    const vistos = new Set<string>();
    for (const q of ayuda.preguntas) {
      expect(vistos.has(q.id), `id repetido: ${q.id}`).toBe(false);
      vistos.add(q.id);
      expect(categorias.has(q.categoria), `categoría inválida en ${q.id}`).toBe(
        true,
      );
      expect(q.roles.length).toBeGreaterThan(0);
      q.roles.forEach((r) =>
        expect(rolesValidos.has(r), `rol inválido en ${q.id}`).toBe(true),
      );
      expect(q.respuesta.length).toBeGreaterThan(0);
    }
  });

  it("cada rol tiene preguntas", () => {
    for (const rol of [
      null,
      "COORDINADOR",
      "DOCENTE",
      "CPR",
      "ALUMNO",
    ] as const) {
      expect(filtrarPreguntas(ayuda.preguntas, { rol }).length).toBeGreaterThan(
        5,
      );
    }
  });
});
