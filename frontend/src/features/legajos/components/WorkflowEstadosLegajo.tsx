import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import { useCarga } from "../../../shared/hooks/useCarga";
import { fetchTablaWorkflow } from "../api/legajosApi";
import {
  estadosAlternativos,
  estadosLegajo,
  nombresRol,
  recorridoPrincipal,
} from "../data/workflowLegajo";
import type { EstadoLegajo, TransicionLegajo } from "../types/legajo";
import { BadgeEstado } from "./BadgeEstado";

interface WorkflowEstadosLegajoProps {
  estadoActual?: EstadoLegajo;
}

const aclaraciones: Record<string, string> = {
  OBSERVAR: "Requiere comentario; se envía por email al aspirante.",
  APROBAR: "Genera el número de legajo AÑO-COHORTE-SECUENCIAL.",
  ENVIAR: "Requiere la documentación obligatoria completa.",
  CORREGIR: "Requiere la documentación obligatoria completa.",
  VENCER: "Tarea diaria: 30 días en Completado sin matricular.",
  GRADUAR: "Tarea diaria: seminarios aprobados y fecha de aprobación CPR.",
  MARCAR_RIESGO: "Tarea diaria del semáforo al pasar a ROJO.",
  NORMALIZAR: "Al asignar semáforo VERDE desde el panel de alertas.",
  DAR_BAJA: "Requiere comentario.",
};

export function WorkflowEstadosLegajo({
  estadoActual,
}: WorkflowEstadosLegajoProps) {
  const { estado, recargar } = useCarga(fetchTablaWorkflow, []);
  const transicionesLegajo: TransicionLegajo[] =
    estado.tipo === "ok" ? estado.datos : [];

  return (
    <div className="space-y-8">
      <section aria-labelledby="recorrido-principal-title">
        <h2 id="recorrido-principal-title" className="ui-section-title">
          Recorrido principal
        </h2>
        <p className="mt-2 text-sm leading-6 text-neutral-600">
          Secuencia normal desde el inicio de la inscripción hasta la
          graduación.
        </p>

        {/* Grilla de pasos numerados: con 6 estados en una sola fila las cards quedaban
            más angostas que los badges ("Completado", "En Revisión") y estos se salían. */}
        <ol className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {recorridoPrincipal.map((estado, index) => (
            <li key={estado} className="min-w-0">
              <div
                className={
                  estadoActual === estado
                    ? "h-full rounded-lg border-2 border-utn-600 bg-utn-50 p-4 shadow-xs"
                    : "h-full rounded-lg border border-neutral-200 bg-neutral-50/60 p-4"
                }
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    aria-hidden="true"
                    className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-utn-600 text-xs font-bold text-white"
                  >
                    {index + 1}
                  </span>
                  <BadgeEstado
                    estado={estado}
                    estadoActual={estadoActual === estado}
                  />
                </div>
                <p className="mt-3 text-sm leading-5 text-neutral-600">
                  {estadosLegajo[estado].descripcion}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="estados-alternativos-title">
        <h2 id="estados-alternativos-title" className="ui-section-title">
          Estados alternativos
        </h2>
        <p className="mt-2 text-sm leading-6 text-neutral-600">
          Desvíos, estados de seguimiento y cierres previstos por el SRS.
        </p>

        <ul className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {estadosAlternativos.map((estado) => (
            <li
              key={estado}
              className={
                estadoActual === estado
                  ? "rounded-lg border-2 border-utn-600 bg-utn-50 p-4 shadow-xs"
                  : "rounded-lg border border-neutral-200 bg-neutral-50/60 p-4"
              }
            >
              <BadgeEstado
                estado={estado}
                estadoActual={estadoActual === estado}
              />
              <p className="mt-3 text-sm leading-5 text-neutral-600">
                {estadosLegajo[estado].descripcion}
              </p>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="transiciones-title">
        <h2 id="transiciones-title" className="ui-section-title">
          Transiciones permitidas
        </h2>
        <p className="mt-2 text-sm leading-6 text-neutral-600">
          Tabla publicada por el backend, que valida cada cambio de estado y el
          rol que lo ejecuta.
        </p>

        {estado.tipo === "cargando" && <Cargando />}
        {estado.tipo === "error" && (
          <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
        )}

        <div
          className="ui-table-shell mt-5"
          role="region"
          aria-label="Tabla de transiciones permitidas"
          tabIndex={0}
        >
          <table className="ui-table">
            <thead>
              <tr>
                <th scope="col">Acción</th>
                <th scope="col">Desde</th>
                <th scope="col">Hacia</th>
                <th scope="col">Rol</th>
                <th scope="col">Condición</th>
              </tr>
            </thead>
            <tbody>
              {transicionesLegajo.map((transicion) => (
                <tr
                  key={`${transicion.accion}-${transicion.desde}-${transicion.hacia}`}
                >
                  <th
                    scope="row"
                    className="whitespace-nowrap px-4 py-3.5 font-semibold text-neutral-950"
                  >
                    {transicion.nombre}
                  </th>
                  <td className="px-4 py-3.5">
                    <BadgeEstado estado={transicion.desde} />
                  </td>
                  <td className="px-4 py-3.5">
                    <BadgeEstado estado={transicion.hacia} />
                  </td>
                  <td className="whitespace-nowrap px-4 py-3.5 text-neutral-700">
                    {nombresRol[transicion.rol]}
                  </td>
                  <td className="min-w-64 px-4 py-3.5 leading-5 text-neutral-600">
                    {transicion.automatica && (
                      <span className="mr-2 inline-flex rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-xs font-semibold text-violet-900">
                        Automática
                      </span>
                    )}
                    {aclaraciones[transicion.accion] ??
                      "Sin condición adicional en el SRS."}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
