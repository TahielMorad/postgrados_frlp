import { Fragment, useMemo, useState } from "react";
import { Link } from "react-router";
import { useAuth } from "../../../shared/auth/AuthContext";
import { EmptyState } from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import contenido from "../data/preguntas.json";
import type { ContenidoAyuda, PreguntaAyuda } from "../types";
import { filtrarPreguntas } from "../utils/filtrarPreguntas";

const ayuda = contenido as ContenidoAyuda;

const MANUAL_PDF = "/ayuda/Manual_de_Usuario_Sistema_Posgrados.pdf";
const FAQ_PDF = "/ayuda/Preguntas_Frecuentes_Sistema_Posgrados.pdf";

/** Convierte **texto** en negrita. No interpreta HTML. */
function Texto({ texto }: { texto: string }) {
  const partes = texto.split(/\*\*(.+?)\*\*/g);
  return (
    <>
      {partes.map((parte, i) =>
        i % 2 === 1 ? (
          <strong key={i} className="font-semibold text-neutral-950">
            {parte}
          </strong>
        ) : (
          <Fragment key={i}>{parte}</Fragment>
        ),
      )}
    </>
  );
}

function Respuesta({ p }: { p: PreguntaAyuda }) {
  const items = p.respuesta.map((r, i) => (
    <li key={i}>
      <Texto texto={r} />
    </li>
  ));
  return (
    <div className="space-y-2 text-sm leading-relaxed text-neutral-700">
      {p.pasos ? (
        <ol className="list-decimal space-y-1.5 pl-5">{items}</ol>
      ) : p.lista ? (
        <ul className="list-disc space-y-1.5 pl-5">{items}</ul>
      ) : (
        p.respuesta.map((r, i) => (
          <p key={i}>
            <Texto texto={r} />
          </p>
        ))
      )}
      {p.ver && (
        <p className="pt-1">
          <Link to={p.ver} className="ui-text-link font-semibold">
            Ir a esa pantalla →
          </Link>
        </p>
      )}
    </div>
  );
}

/** Preguntas frecuentes, filtradas por el rol de quien consulta. */
export function AyudaPage() {
  const { usuario } = useAuth();
  const rol = usuario?.rol ?? null;
  const [busqueda, setBusqueda] = useState("");
  const [categoria, setCategoria] = useState<string | null>(null);
  const [todosLosRoles, setTodosLosRoles] = useState(false);

  const deMiRol = useMemo(
    () => filtrarPreguntas(ayuda.preguntas, { rol, todosLosRoles }),
    [rol, todosLosRoles],
  );
  const resultados = useMemo(
    () =>
      filtrarPreguntas(ayuda.preguntas, {
        rol,
        todosLosRoles,
        busqueda,
        categoria,
      }),
    [rol, todosLosRoles, busqueda, categoria],
  );
  // Solo se ofrecen las categorías que tienen preguntas para este rol.
  const categorias = ayuda.categorias.filter((c) =>
    deMiRol.some((p) => p.categoria === c.id),
  );
  const porCategoria = categorias
    .map((c) => ({
      ...c,
      preguntas: resultados.filter((p) => p.categoria === c.id),
    }))
    .filter((c) => c.preguntas.length > 0);

  const chip = (activa: boolean) =>
    `rounded-full border px-3 py-1.5 text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-utn-300 ${
      activa
        ? "border-utn-600 bg-utn-600 text-white"
        : "border-neutral-300 bg-white text-neutral-700 hover:border-utn-400"
    }`;

  return (
    <PageLayout width="content">
      <PageHeader
        eyebrow="Ayuda"
        title="Preguntas frecuentes"
        description={
          usuario
            ? "Respuestas rápidas para las dudas más comunes de tu rol. Escribí en el buscador o elegí un tema."
            : "Respuestas rápidas para aspirantes y usuarios del sistema. Escribí en el buscador o elegí un tema."
        }
      />

      <div className="ui-surface mb-6 space-y-4 p-5">
        <div>
          <label htmlFor="buscar-ayuda" className="ui-label">
            Buscar
          </label>
          <input
            id="buscar-ayuda"
            type="search"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            placeholder='Ej.: "contraseña", "pdf", "nota"'
            className="ui-control"
            autoComplete="off"
          />
        </div>
        <div
          className="flex flex-wrap gap-2"
          role="group"
          aria-label="Filtrar por tema"
        >
          <button
            type="button"
            className={chip(categoria === null)}
            aria-pressed={categoria === null}
            onClick={() => setCategoria(null)}
          >
            Todos los temas
          </button>
          {categorias.map((c) => (
            <button
              key={c.id}
              type="button"
              className={chip(categoria === c.id)}
              aria-pressed={categoria === c.id}
              onClick={() => setCategoria(categoria === c.id ? null : c.id)}
            >
              {c.titulo}
            </button>
          ))}
        </div>
        {usuario && (
          <label className="flex items-center gap-2 text-sm text-neutral-700">
            <input
              type="checkbox"
              className="ui-checkbox"
              checked={todosLosRoles}
              onChange={(e) => {
                setTodosLosRoles(e.target.checked);
                setCategoria(null);
              }}
            />
            Ver también las preguntas de los demás roles
          </label>
        )}
      </div>

      <p className="mb-4 text-sm text-neutral-600" role="status">
        {resultados.length === 1
          ? "1 pregunta"
          : `${resultados.length} preguntas`}
        {busqueda.trim() && ` para "${busqueda.trim()}"`}
      </p>

      {porCategoria.length === 0 ? (
        <EmptyState title="No encontramos preguntas con esas palabras">
          Probá con otras palabras o elegí "Todos los temas". Si tu duda sigue,
          escribile a la coordinación de posgrado.
        </EmptyState>
      ) : (
        <div className="space-y-8">
          {porCategoria.map((c) => (
            <section key={c.id} aria-labelledby={`cat-${c.id}`}>
              <h2 id={`cat-${c.id}`} className="ui-section-title mb-3">
                {c.titulo}
              </h2>
              <div className="divide-y divide-neutral-200 overflow-hidden rounded-xl border border-neutral-200 bg-white">
                {c.preguntas.map((p) => (
                  <details key={p.id} id={p.id} className="group">
                    <summary className="flex cursor-pointer list-none items-start justify-between gap-4 px-5 py-4 font-semibold text-neutral-950 hover:bg-neutral-50 focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-inset focus-visible:ring-utn-300 [&::-webkit-details-marker]:hidden">
                      <span>{p.pregunta}</span>
                      <span
                        aria-hidden="true"
                        className="mt-0.5 shrink-0 text-utn-600 transition-transform group-open:rotate-45"
                      >
                        +
                      </span>
                    </summary>
                    <div className="px-5 pb-5">
                      <Respuesta p={p} />
                    </div>
                  </details>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      <div className="ui-surface mt-10 flex flex-wrap items-center justify-between gap-4 p-5">
        <p className="text-sm text-neutral-700">
          ¿Necesitás el paso a paso completo, con capturas de cada pantalla?
        </p>
        <div className="flex flex-wrap gap-2">
          <a
            href={MANUAL_PDF}
            download
            className="ui-button ui-button-primary ui-button-sm"
          >
            Descargar manual de usuario (PDF)
          </a>
          <a
            href={FAQ_PDF}
            download
            className="ui-button ui-button-secondary ui-button-sm"
          >
            Descargar estas preguntas (PDF)
          </a>
        </div>
      </div>
    </PageLayout>
  );
}
