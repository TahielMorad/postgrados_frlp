import { useRef, useState, type FormEvent } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import {
  EmptyState,
  FeedbackMessage,
} from "../../../shared/components/FeedbackMessage";
import { Modal } from "../../../shared/components/Modal";
import { useCarga } from "../../../shared/hooks/useCarga";
import { validarArchivoPdf } from "../../documentos/utils/validarArchivo";
import { corregirEntrega, fetchEntregas } from "../api/entregasApi";
import type { EntregaTrabajoFinal, TrabajoFinal } from "../types/graduacion";
import { HistorialEntregas } from "./HistorialEntregas";

function FormularioCorreccion({
  entrega,
  onCancelar,
  onGuardado,
}: {
  entrega: EntregaTrabajoFinal;
  onCancelar: () => void;
  onGuardado: () => void;
}) {
  const inputArchivo = useRef<HTMLInputElement>(null);
  const [resultado, setResultado] = useState<"OBSERVADA" | "APROBADA">(
    "OBSERVADA",
  );
  const [devolucion, setDevolucion] = useState("");
  const [archivo, setArchivo] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  function seleccionar(seleccionado: File | undefined) {
    setError(null);
    if (!seleccionado) return setArchivo(null);
    const problema = validarArchivoPdf(seleccionado);
    if (problema) {
      setError(problema);
      setArchivo(null);
      if (inputArchivo.current) inputArchivo.current.value = "";
      return;
    }
    setArchivo(seleccionado);
  }

  async function guardar(e: FormEvent) {
    e.preventDefault();
    if (resultado === "OBSERVADA" && !devolucion.trim()) {
      setError(
        "Para observar la entrega escribí la devolución para el alumno.",
      );
      return;
    }
    setGuardando(true);
    setError(null);
    try {
      await corregirEntrega(entrega.id, resultado, devolucion, archivo);
      onGuardado();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo guardar la corrección."));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form
      onSubmit={guardar}
      className="space-y-4 rounded-lg border border-utn-200 bg-utn-50/40 p-4"
      noValidate
    >
      <h3 className="font-display text-base font-bold text-neutral-950">
        Corregir versión {entrega.version}
      </h3>
      <fieldset>
        <legend className="ui-label">Resultado *</legend>
        <div className="mt-2 flex flex-wrap gap-4 text-sm">
          {(
            [
              ["OBSERVADA", "Con observaciones (el alumno sube otra versión)"],
              ["APROBADA", "Aprobada"],
            ] as const
          ).map(([valor, texto]) => (
            <label key={valor} className="flex items-center gap-2">
              <input
                type="radio"
                name="resultado"
                value={valor}
                checked={resultado === valor}
                onChange={() => setResultado(valor)}
              />
              {texto}
            </label>
          ))}
        </div>
      </fieldset>
      <div>
        <label htmlFor="corr-devolucion" className="ui-label">
          Devolución para el alumno {resultado === "OBSERVADA" && "*"}
        </label>
        <textarea
          id="corr-devolucion"
          rows={4}
          maxLength={5000}
          value={devolucion}
          onChange={(e) => setDevolucion(e.target.value)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="corr-archivo" className="ui-label">
          PDF con correcciones (opcional)
        </label>
        <input
          ref={inputArchivo}
          id="corr-archivo"
          type="file"
          accept="application/pdf,.pdf"
          onChange={(e) => seleccionar(e.target.files?.[0])}
          className="ui-control"
        />
      </div>
      <p className="ui-help">
        El alumno recibe un email con el resultado y la devolución.
      </p>
      {error && (
        <FeedbackMessage tone="error" role="alert">
          {error}
        </FeedbackMessage>
      )}
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" onClick={onCancelar}>
          Cancelar
        </Button>
        <Button type="submit" loading={guardando}>
          Guardar corrección
        </Button>
      </div>
    </form>
  );
}

/** Historial de entregas del alumno; el CPR puede corregir la pendiente. */
export function ModalEntregas({
  trabajo,
  puedeCorregir,
  onClose,
  onCorregida,
}: {
  trabajo: TrabajoFinal;
  puedeCorregir: boolean;
  onClose: () => void;
  onCorregida: () => void;
}) {
  const { estado, recargar } = useCarga(
    (signal) => fetchEntregas(trabajo.id, signal),
    [trabajo.id],
  );
  const [corrigiendo, setCorrigiendo] = useState<EntregaTrabajoFinal | null>(
    null,
  );

  return (
    <Modal
      titulo={`Entregas: ${trabajo.estudiante}`}
      descripcion={`${trabajo.tipo} · ${trabajo.titulo}`}
      onClose={onClose}
      ancho="lg"
    >
      {estado.tipo === "cargando" && <Cargando texto="Cargando entregas..." />}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" &&
        (estado.datos.length === 0 ? (
          <EmptyState title="Sin entregas">
            El alumno todavía no subió ninguna versión.
          </EmptyState>
        ) : (
          <div className="space-y-5">
            {corrigiendo && (
              <FormularioCorreccion
                entrega={corrigiendo}
                onCancelar={() => setCorrigiendo(null)}
                onGuardado={() => {
                  setCorrigiendo(null);
                  recargar();
                  onCorregida();
                }}
              />
            )}
            <HistorialEntregas
              entregas={estado.datos}
              acciones={(e) =>
                puedeCorregir &&
                e.estado === "EN_CORRECCION" &&
                corrigiendo?.id !== e.id && (
                  <Button size="sm" onClick={() => setCorrigiendo(e)}>
                    Corregir
                  </Button>
                )
              }
            />
          </div>
        ))}
    </Modal>
  );
}
