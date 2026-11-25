import { useCallback, useId, useState } from "react";
import { Button } from "../../../shared/components/Button";
import { Modal } from "../../../shared/components/Modal";
import { WorkflowEstadosLegajo } from "./WorkflowEstadosLegajo";

/**
 * Botón con tooltip que abre el workflow de estados del legajo en un modal.
 * El tooltip aparece con hover y con foco de teclado, y queda asociado al botón
 * por aria-describedby para los lectores de pantalla.
 */
export function WorkflowEstadosButton() {
  const [abierto, setAbierto] = useState(false);
  const tooltipId = useId();
  const cerrar = useCallback(() => setAbierto(false), []);

  return (
    <>
      <span className="group relative inline-flex">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => setAbierto(true)}
          aria-haspopup="dialog"
          aria-describedby={tooltipId}
        >
          <svg
            aria-hidden="true"
            viewBox="0 0 20 20"
            fill="currentColor"
            className="h-4 w-4 text-utn-700"
          >
            <path
              fillRule="evenodd"
              d="M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-7-4a1 1 0 1 1-2 0 1 1 0 0 1 2 0ZM9 9a.75.75 0 0 0 0 1.5h.25v3.25a.75.75 0 0 0 1.5 0V9.75A.75.75 0 0 0 10 9H9Z"
              clipRule="evenodd"
            />
          </svg>
          Workflow de estados
        </Button>
        <span
          id={tooltipId}
          role="tooltip"
          className="pointer-events-none absolute top-full right-0 z-20 mt-2 w-64 rounded-lg bg-neutral-950 px-3 py-2 text-xs leading-5 font-normal text-white opacity-0 shadow-lg transition-opacity duration-150 group-focus-within:opacity-100 group-hover:opacity-100 motion-reduce:transition-none"
        >
          Estados del legajo, recorrido principal y qué rol puede hacer cada
          cambio de estado.
          <span
            aria-hidden="true"
            className="absolute -top-1 right-6 h-2 w-2 rotate-45 bg-neutral-950"
          />
        </span>
      </span>

      {abierto && (
        <Modal
          titulo="Workflow de estados del legajo"
          descripcion="Recorrido del legajo y transiciones que valida el backend según el rol."
          onClose={cerrar}
          ancho="xl"
        >
          <WorkflowEstadosLegajo />
        </Modal>
      )}
    </>
  );
}
