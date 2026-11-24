import { useEffect, useState, type FormEvent } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { Modal } from "../../../shared/components/Modal";
import { cambiarEstadoLegajo, fetchTransiciones } from "../api/legajosApi";
import type { LegajoListado, TransicionLegajo } from "../types/legajo";
import { BadgeEstado } from "./BadgeEstado";

interface ModalCambioEstadoProps {
  legajo: LegajoListado;
  /** Si no se pasan, se piden al backend. */
  transiciones?: TransicionLegajo[];
  onClose: () => void;
  onGuardado: () => void;
}

export function ModalCambioEstado({
  legajo,
  transiciones: transicionesIniciales,
  onClose,
  onGuardado,
}: ModalCambioEstadoProps) {
  const [transiciones, setTransiciones] = useState<TransicionLegajo[] | null>(
    transicionesIniciales ?? null,
  );
  const [accion, setAccion] = useState<string>(
    transicionesIniciales?.[0]?.hacia ?? "",
  );
  const [comentario, setComentario] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (transicionesIniciales) return;
    fetchTransiciones(legajo.id)
      .then((lista) => {
        setTransiciones(lista);
        setAccion(lista[0]?.hacia ?? "");
      })
      .catch((err) =>
        setError(mensajeDe(err, "No se pudieron cargar las acciones.")),
      );
  }, [legajo.id, transicionesIniciales]);

  const seleccionada = transiciones?.find((t) => t.hacia === accion);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!seleccionada) return;
    if (seleccionada.requiereComentario && !comentario.trim()) {
      setError(`La acción "${seleccionada.nombre}" requiere un comentario.`);
      return;
    }
    setError(null);
    setCargando(true);
    try {
      await cambiarEstadoLegajo(legajo.id, seleccionada.hacia, comentario);
      onGuardado();
      onClose();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo actualizar el estado del legajo."));
    } finally {
      setCargando(false);
    }
  }

  return (
    <Modal
      titulo="Cambiar estado del legajo"
      descripcion={
        <>
          Estudiante:{" "}
          <span className="font-semibold text-neutral-900">
            {legajo.apellido}, {legajo.nombre}
          </span>
        </>
      }
      onClose={onClose}
    >
      <div className="flex items-center gap-3 rounded-lg border border-neutral-200 bg-neutral-50 p-3 text-sm">
        <span className="font-medium text-neutral-600">Estado actual:</span>
        <BadgeEstado estado={legajo.estado} />
      </div>

      {transiciones && transiciones.length === 0 ? (
        <FeedbackMessage tone="info" className="mt-5">
          No hay acciones disponibles para la coordinación en este estado. Las
          transiciones automáticas (vencimiento, graduación) las ejecuta el
          sistema, y las del aspirante las realiza él mismo.
        </FeedbackMessage>
      ) : (
        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <fieldset>
            <legend className="ui-label">Acción *</legend>
            <div className="mt-2 grid gap-2">
              {(transiciones ?? []).map((t) => (
                <label
                  key={t.accion + t.hacia}
                  className={`flex cursor-pointer items-center gap-3 rounded-md border p-3 text-sm ${
                    accion === t.hacia
                      ? "border-utn-400 bg-utn-50"
                      : "border-neutral-200 bg-white hover:bg-neutral-50"
                  }`}
                >
                  <input
                    type="radio"
                    name="accion"
                    value={t.hacia}
                    checked={accion === t.hacia}
                    onChange={() => setAccion(t.hacia)}
                  />
                  <span className="font-semibold text-neutral-900">
                    {t.nombre}
                  </span>
                  <span aria-hidden="true" className="text-neutral-400">
                    →
                  </span>
                  <BadgeEstado estado={t.hacia} />
                </label>
              ))}
            </div>
          </fieldset>

          <div>
            <label htmlFor="comentario" className="ui-label">
              Comentario {seleccionada?.requiereComentario ? "*" : "(opcional)"}
            </label>
            <textarea
              id="comentario"
              rows={3}
              value={comentario}
              onChange={(e) => setComentario(e.target.value)}
              placeholder={
                seleccionada?.accion === "OBSERVAR"
                  ? "Ej.: Falta copia del título. Se enviará por email al aspirante."
                  : "Detalle o motivo del cambio de estado"
              }
              aria-invalid={Boolean(error && seleccionada?.requiereComentario)}
              className="ui-control"
            />
          </div>

          {error && (
            <FeedbackMessage role="alert" tone="error">
              {error}
            </FeedbackMessage>
          )}

          <div className="flex justify-end gap-3 border-t border-neutral-200 pt-3">
            <Button type="button" variant="secondary" onClick={onClose}>
              Cancelar
            </Button>
            <Button type="submit" loading={cargando} disabled={!seleccionada}>
              Confirmar
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
}
