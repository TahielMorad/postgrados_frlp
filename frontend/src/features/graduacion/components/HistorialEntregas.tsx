import { useState, type ReactNode } from "react";
import { Button } from "../../../shared/components/Button";
import { formatearFechaHora } from "../../../shared/utils/formato";
import { VisorPdf } from "../../documentos/components/VisorPdf";
import { descargarEntrega } from "../api/entregasApi";
import type { EntregaTrabajoFinal, EstadoEntrega } from "../types/graduacion";

const estilos: Record<EstadoEntrega, { nombre: string; className: string }> = {
  EN_CORRECCION: {
    nombre: "En corrección",
    className: "border-amber-300 bg-amber-50 text-amber-900",
  },
  OBSERVADA: {
    nombre: "Observada",
    className: "border-red-300 bg-red-50 text-red-900",
  },
  APROBADA: {
    nombre: "Aprobada",
    className: "border-emerald-300 bg-emerald-50 text-emerald-900",
  },
};

export function BadgeEntrega({ estado }: { estado: EstadoEntrega }) {
  const { nombre, className } = estilos[estado];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold whitespace-nowrap ${className}`}
    >
      <span
        aria-hidden="true"
        className="h-1.5 w-1.5 rounded-full bg-current opacity-70"
      />
      {nombre}
    </span>
  );
}

interface HistorialEntregasProps {
  entregas: EntregaTrabajoFinal[];
  /** Acción extra por entrega (ej. el botón "Corregir" del CPR). */
  acciones?: (entrega: EntregaTrabajoFinal) => ReactNode;
}

/** Versiones del trabajo final, de la más reciente a la más antigua. */
export function HistorialEntregas({
  entregas,
  acciones,
}: HistorialEntregasProps) {
  const [visor, setVisor] = useState<{
    entrega: EntregaTrabajoFinal;
    cual: "archivo" | "correccion";
  } | null>(null);

  return (
    <>
      <ol className="space-y-4" aria-label="Entregas del trabajo final">
        {entregas.map((e) => (
          <li key={e.id} className="ui-surface p-4 sm:p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="font-display text-base font-bold text-neutral-950">
                  Versión {e.version}
                </h3>
                <p className="text-xs text-neutral-500">
                  Subida el {formatearFechaHora(e.fechaSubida)}
                  {e.nombreOriginal && ` · ${e.nombreOriginal}`}
                </p>
              </div>
              <BadgeEntrega estado={e.estado} />
            </div>

            {e.comentarioAlumno && (
              <p className="mt-3 text-sm text-neutral-700">
                <span className="font-semibold">Comentario del alumno:</span>{" "}
                {e.comentarioAlumno}
              </p>
            )}

            {e.estado !== "EN_CORRECCION" && (
              <div className="mt-3 rounded-lg border border-neutral-200 bg-neutral-50 p-3 text-sm">
                <p className="font-semibold text-neutral-900">
                  Devolución del CPR
                  <span className="font-normal text-neutral-500">
                    {" "}
                    · {formatearFechaHora(e.fechaCorreccion)}
                  </span>
                </p>
                <p className="mt-1 whitespace-pre-line text-neutral-700">
                  {e.devolucionCpr || "Sin comentarios."}
                </p>
              </div>
            )}

            <div className="mt-4 flex flex-wrap gap-2">
              <Button
                size="sm"
                variant="secondary"
                onClick={() => setVisor({ entrega: e, cual: "archivo" })}
              >
                Ver PDF entregado
              </Button>
              {e.tieneCorreccionPdf && (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => setVisor({ entrega: e, cual: "correccion" })}
                >
                  Ver PDF corregido
                </Button>
              )}
              {acciones?.(e)}
            </div>
          </li>
        ))}
      </ol>

      {visor && (
        <VisorPdf
          key={`${visor.entrega.id}-${visor.cual}`}
          titulo={
            visor.cual === "archivo"
              ? `Versión ${visor.entrega.version}`
              : `Corrección de la versión ${visor.entrega.version}`
          }
          cargar={() => descargarEntrega(visor.entrega.id, visor.cual)}
          onClose={() => setVisor(null)}
        />
      )}
    </>
  );
}
