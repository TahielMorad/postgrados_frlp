import { Link } from "react-router";
import { EmptyState } from "../../../shared/components/FeedbackMessage";
import { formatearFecha } from "../../../shared/utils/formato";
import type { LegajoListado } from "../types/legajo";
import { BadgeEstado } from "./BadgeEstado";
import { BadgeSemaforo } from "./BadgeSemaforo";

interface TablaLegajosProps {
  legajos: LegajoListado[];
  onCambiarEstado?: (legajo: LegajoListado) => void;
}

const celda = "whitespace-nowrap px-4 py-3.5";

export function TablaLegajos({ legajos, onCambiarEstado }: TablaLegajosProps) {
  if (legajos.length === 0) {
    return (
      <EmptyState role="status" title="No se encontraron resultados">
        <p>Revisá el DNI ingresado o probá con otros filtros.</p>
      </EmptyState>
    );
  }

  return (
    <div
      className="ui-table-shell"
      role="region"
      aria-label="Tabla de resultados de legajos"
      tabIndex={0}
    >
      <table className="ui-table">
        <thead>
          <tr>
            <th scope="col">Nº Legajo</th>
            <th scope="col">Apellido y nombre</th>
            <th scope="col">DNI</th>
            <th scope="col">Estado</th>
            <th scope="col">Semáforo</th>
            <th scope="col">Cohorte</th>
            <th scope="col">Carrera</th>
            <th scope="col">Beca</th>
            <th scope="col">Fecha inscripción</th>
            {onCambiarEstado && <th scope="col">Acciones</th>}
          </tr>
        </thead>
        <tbody>
          {legajos.map((legajo) => (
            <tr key={legajo.id}>
              <td className={`${celda} font-semibold text-neutral-950`}>
                {legajo.numeroLegajo ?? "Sin asignar"}
              </td>
              <td className={`${celda} text-neutral-900`}>
                <Link
                  to={`/coordinador/legajos/${legajo.id}`}
                  className="ui-text-link"
                >
                  {legajo.apellido}, {legajo.nombre}
                </Link>
              </td>
              <td className={`${celda} text-neutral-700`}>{legajo.dni}</td>
              <td className={celda}>
                <BadgeEstado estado={legajo.estado} />
              </td>
              <td className={celda}>
                {["ACTIVO", "EN_RIESGO"].includes(legajo.estado) ? (
                  <BadgeSemaforo nivel={legajo.semaforo} />
                ) : (
                  <span className="text-neutral-400">—</span>
                )}
              </td>
              <td className={`${celda} text-neutral-700`}>{legajo.cohorte}</td>
              <td className="min-w-72 px-4 py-3.5 text-neutral-700">
                {legajo.carrera}
              </td>
              <td className={`${celda} text-neutral-700`}>
                {legajo.tieneBeca ? "Sí" : "No"}
              </td>
              <td className={`${celda} text-neutral-700`}>
                {formatearFecha(legajo.fechaInscripcion)}
              </td>
              {onCambiarEstado && (
                <td className={celda}>
                  <button
                    type="button"
                    onClick={() => onCambiarEstado(legajo)}
                    className="inline-flex items-center gap-1 text-xs font-bold uppercase tracking-wider text-utn-700 hover:text-utn-900 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-utn-500"
                  >
                    Gestionar estado
                    <span className="sr-only">
                      {" "}
                      de {legajo.apellido}, {legajo.nombre}
                    </span>
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
