import { useState, type FormEvent } from "react";
import { Button } from "../../../shared/components/Button";
import type {
  EstadoLegajo,
  FiltroBeca,
  FiltrosLegajo as FiltrosLegajoValues,
  NivelSemaforo,
} from "../types/legajo";

interface Opcion {
  valor: string;
  nombre: string;
}

interface FiltrosLegajoProps {
  filtrosIniciales: FiltrosLegajoValues;
  estados: Opcion[];
  cohortes: Opcion[];
  carreras: Opcion[];
  onAplicar: (filtros: FiltrosLegajoValues) => void;
}

function Selector({
  id,
  etiqueta,
  valor,
  opciones,
  todos,
  onChange,
}: {
  id: string;
  etiqueta: string;
  valor: string;
  opciones: Opcion[];
  todos: string;
  onChange: (valor: string) => void;
}) {
  return (
    <div>
      <label htmlFor={id} className="ui-label">
        {etiqueta}
      </label>
      <select
        id={id}
        value={valor}
        onChange={(e) => onChange(e.target.value)}
        className="ui-control"
      >
        <option value="">{todos}</option>
        {opciones.map((o) => (
          <option key={o.valor} value={o.valor}>
            {o.nombre}
          </option>
        ))}
      </select>
    </div>
  );
}

export function FiltrosLegajo({
  filtrosIniciales,
  estados,
  cohortes,
  carreras,
  onAplicar,
}: FiltrosLegajoProps) {
  const [filtros, setFiltros] = useState(filtrosIniciales);

  function actualizar<K extends keyof FiltrosLegajoValues>(
    clave: K,
    valor: FiltrosLegajoValues[K],
  ) {
    setFiltros((actuales) => ({ ...actuales, [clave]: valor }));
  }

  function aplicarFiltros(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onAplicar(filtros);
  }

  function limpiarFiltros() {
    setFiltros(filtrosIniciales);
    onAplicar(filtrosIniciales);
  }

  return (
    <form
      onSubmit={aplicarFiltros}
      aria-label="Filtros de búsqueda de legajos"
      className="ui-surface border-t-4 border-t-utn-500 p-5 sm:p-6"
    >
      <div className="grid gap-5 md:grid-cols-3 xl:grid-cols-6">
        <div className="md:col-span-3 xl:col-span-1">
          <label htmlFor="busqueda-legajo" className="ui-label">
            DNI, apellido o email
          </label>
          <input
            id="busqueda-legajo"
            type="search"
            autoComplete="off"
            value={filtros.busqueda}
            onChange={(e) => actualizar("busqueda", e.target.value)}
            className="ui-control"
            placeholder="Ej.: 30456789 o González"
          />
        </div>

        <Selector
          id="estado-legajo"
          etiqueta="Estado"
          valor={filtros.estado}
          opciones={estados}
          todos="Todos"
          onChange={(v) => actualizar("estado", v as EstadoLegajo | "")}
        />
        <Selector
          id="cohorte-legajo"
          etiqueta="Cohorte"
          valor={filtros.cohorte}
          opciones={cohortes}
          todos="Todas"
          onChange={(v) => actualizar("cohorte", v)}
        />
        <Selector
          id="carrera-legajo"
          etiqueta="Carrera"
          valor={filtros.carrera}
          opciones={carreras}
          todos="Todas"
          onChange={(v) => actualizar("carrera", v)}
        />
        <Selector
          id="beca-legajo"
          etiqueta="Tiene beca"
          valor={filtros.beca}
          opciones={[
            { valor: "SI", nombre: "Sí" },
            { valor: "NO", nombre: "No" },
          ]}
          todos="Todos"
          onChange={(v) => actualizar("beca", v as FiltroBeca)}
        />
        <Selector
          id="semaforo-legajo"
          etiqueta="Semáforo"
          valor={filtros.semaforo}
          opciones={[
            { valor: "VERDE", nombre: "Verde" },
            { valor: "AMARILLO", nombre: "Amarillo" },
            { valor: "ROJO", nombre: "Rojo" },
          ]}
          todos="Todos"
          onChange={(v) => actualizar("semaforo", v as NivelSemaforo | "")}
        />
      </div>

      <div className="mt-6 flex flex-col-reverse gap-3 border-t border-neutral-200 pt-5 sm:flex-row sm:justify-end">
        <Button type="button" onClick={limpiarFiltros} variant="secondary">
          Limpiar filtros
        </Button>
        <Button type="submit">Buscar</Button>
      </div>
    </form>
  );
}
