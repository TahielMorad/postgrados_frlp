import { useState } from "react";
import { fetchCohortes } from "../features/cohortes/api/cohortesApi";
import {
  fetchCarreras,
  fetchLegajos,
} from "../features/legajos/api/legajosApi";
import { ExportarLegajosButton } from "../features/legajos/components/ExportarLegajosButton";
import { FiltrosLegajo } from "../features/legajos/components/FiltrosLegajo";
import { ModalCambioEstado } from "../features/legajos/components/ModalCambioEstado";
import { TablaLegajos } from "../features/legajos/components/TablaLegajos";
import { WorkflowEstadosLegajo } from "../features/legajos/components/WorkflowEstadosLegajo";
import { estadosLegajo } from "../features/legajos/data/workflowLegajo";
import type {
  FiltrosLegajo as FiltrosLegajoValues,
  LegajoListado,
} from "../features/legajos/types/legajo";
import { Button } from "../shared/components/Button";
import { Cargando, ErrorCarga } from "../shared/components/Cargando";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";
import { useCarga } from "../shared/hooks/useCarga";

const TAMANIO_PAGINA = 25;

const filtrosIniciales: FiltrosLegajoValues = {
  busqueda: "",
  estado: "",
  cohorte: "",
  carrera: "",
  beca: "",
  semaforo: "",
};

const opcionesEstado = Object.entries(estadosLegajo).map(([valor, c]) => ({
  valor,
  nombre: c.nombre,
}));

export function LegajosPage() {
  const [filtros, setFiltros] = useState(filtrosIniciales);
  const [pagina, setPagina] = useState(1);
  const [legajoSeleccionado, setLegajoSeleccionado] =
    useState<LegajoListado | null>(null);

  const catalogos = useCarga(async (signal) => {
    const [cohortes, carreras] = await Promise.all([
      fetchCohortes(signal),
      fetchCarreras(signal),
    ]);
    return {
      cohortes: cohortes.map((c) => ({ valor: c.id, nombre: c.nombre })),
      carreras: carreras.map((c) => ({ valor: c.id, nombre: c.nombre })),
    };
  }, []);

  const { estado, recargar } = useCarga(
    (signal) => fetchLegajos(filtros, pagina, TAMANIO_PAGINA, signal),
    [filtros, pagina],
  );

  const total = estado.tipo === "ok" ? estado.datos.total : 0;
  const paginas = Math.max(1, Math.ceil(total / TAMANIO_PAGINA));

  return (
    <PageLayout width="wide">
      <PageHeader
        backTo="/"
        backLabel="Volver al inicio"
        title="Búsqueda y listado de legajos"
      />

      <FiltrosLegajo
        filtrosIniciales={filtrosIniciales}
        estados={opcionesEstado}
        cohortes={
          catalogos.estado.tipo === "ok" ? catalogos.estado.datos.cohortes : []
        }
        carreras={
          catalogos.estado.tipo === "ok" ? catalogos.estado.datos.carreras : []
        }
        onAplicar={(nuevos) => {
          setFiltros(nuevos);
          setPagina(1);
        }}
      />

      <section aria-labelledby="resultados-title" className="mt-9">
        <div className="mb-5 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 id="resultados-title" className="ui-section-title">
              Resultados
            </h2>
            <p aria-live="polite" className="mt-1 text-sm text-neutral-600">
              {estado.tipo === "cargando"
                ? "Buscando..."
                : `${total} legajos encontrados`}
            </p>
          </div>
          <ExportarLegajosButton
            filtros={filtros}
            deshabilitado={total === 0}
          />
        </div>

        {estado.tipo === "cargando" && <Cargando texto="Cargando legajos..." />}
        {estado.tipo === "error" && (
          <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
        )}
        {estado.tipo === "ok" && (
          <>
            <TablaLegajos
              legajos={estado.datos.items}
              onCambiarEstado={setLegajoSeleccionado}
            />
            {paginas > 1 && (
              <nav
                aria-label="Paginación de legajos"
                className="mt-5 flex items-center justify-end gap-3 text-sm"
              >
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={pagina <= 1}
                  onClick={() => setPagina((p) => p - 1)}
                >
                  Anterior
                </Button>
                <span className="font-semibold text-neutral-700">
                  Página {pagina} de {paginas}
                </span>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={pagina >= paginas}
                  onClick={() => setPagina((p) => p + 1)}
                >
                  Siguiente
                </Button>
              </nav>
            )}
          </>
        )}
      </section>

      {legajoSeleccionado && (
        <ModalCambioEstado
          legajo={legajoSeleccionado}
          onClose={() => setLegajoSeleccionado(null)}
          onGuardado={recargar}
        />
      )}

      <details className="ui-surface group mt-9 overflow-hidden">
        <summary className="flex min-h-16 cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 font-display text-lg font-bold text-neutral-950 transition-colors marker:hidden hover:bg-utn-50 focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-inset focus-visible:ring-utn-300 sm:px-6 sm:text-xl [&::-webkit-details-marker]:hidden">
          Consultar workflow de estados
          <span
            aria-hidden="true"
            className="text-2xl font-normal text-utn-700 transition-transform group-open:rotate-45"
          >
            +
          </span>
        </summary>
        <div className="border-t border-neutral-200 p-5 sm:p-6 lg:p-8">
          <WorkflowEstadosLegajo />
        </div>
      </details>
    </PageLayout>
  );
}
