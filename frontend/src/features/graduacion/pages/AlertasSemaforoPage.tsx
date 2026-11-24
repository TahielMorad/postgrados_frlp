import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import {
  EmptyState,
  FeedbackMessage,
} from "../../../shared/components/FeedbackMessage";
import { Modal } from "../../../shared/components/Modal";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import { formatearFechaHora } from "../../../shared/utils/formato";
import { BadgeSemaforo } from "../../legajos/components/BadgeSemaforo";
import {
  asignarVerde,
  fetchAlertas,
  recalcularSemaforo,
} from "../api/graduacionApi";
import type { AlertaSemaforo } from "../types/graduacion";

function motivo(a: AlertaSemaforo): string {
  const partes: string[] = [];
  if (a.porcentajeTiempo !== null)
    partes.push(`${a.porcentajeTiempo}% del plazo`);
  if (a.seminariosAdeudados)
    partes.push(`adeuda ${a.seminariosAdeudados} seminario(s)`);
  if (a.tipoCarrera === "ESPECIALIZACION" && !a.tieneTrabajoFinal)
    partes.push("TFI no iniciado");
  if (a.tipoCarrera === "MAESTRIA" && !a.tieneDirector)
    partes.push("sin director");
  if (a.tipoCarrera === "DOCTORADO" && !a.tieneFechaCpr)
    partes.push("sin fecha CPR");
  return partes.join(" · ");
}

function ModalVerde({
  alerta,
  onClose,
  onGuardado,
}: {
  alerta: AlertaSemaforo;
  onClose: () => void;
  onGuardado: () => void;
}) {
  const [comentario, setComentario] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setGuardando(true);
    setError(null);
    try {
      await asignarVerde(alerta.id, comentario);
      onGuardado();
      onClose();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo asignar el semáforo verde."));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <Modal
      titulo="Asignar semáforo verde"
      descripcion={`${alerta.nombre} — ${alerta.carrera ?? ""}`}
      onClose={onClose}
    >
      <form onSubmit={guardar} className="space-y-4">
        <FeedbackMessage tone="info">
          El verde solo lo asigna la coordinación (BR-008). Se mantiene mientras
          el riesgo no empeore
          {alerta.estado === "EN_RIESGO"
            ? " y el estudiante vuelve a estado Activo"
            : ""}
          .
        </FeedbackMessage>
        <div>
          <label htmlFor="verde-comentario" className="ui-label">
            Motivo (opcional)
          </label>
          <textarea
            id="verde-comentario"
            rows={3}
            value={comentario}
            onChange={(e) => setComentario(e.target.value)}
            className="ui-control"
            placeholder="Ej.: Presentó plan de trabajo con fechas comprometidas."
          />
        </div>
        {error && (
          <FeedbackMessage tone="error" role="alert">
            {error}
          </FeedbackMessage>
        )}
        <div className="flex justify-end gap-3">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancelar
          </Button>
          <Button type="submit" variant="success" loading={guardando}>
            Asignar verde
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function AlertasSemaforoPage() {
  const [nivel, setNivel] = useState<"" | "ROJO" | "AMARILLO">("");
  const { estado, recargar } = useCarga((s) => fetchAlertas(nivel, s), [nivel]);
  const [seleccionada, setSeleccionada] = useState<AlertaSemaforo | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [recalculando, setRecalculando] = useState(false);

  async function recalcular() {
    setRecalculando(true);
    try {
      const r = await recalcularSemaforo();
      setAviso(
        `Recálculo completo: ${r.evaluados} estudiantes evaluados, ${r.cambios} cambios, ${r.nuevosRojos} nuevos en rojo.`,
      );
      recargar();
    } catch (err) {
      setAviso(mensajeDe(err, "No se pudo recalcular."));
    } finally {
      setRecalculando(false);
    }
  }

  return (
    <PageLayout width="wide">
      <PageHeader
        eyebrow="Riesgo académico"
        title="Alertas del semáforo"
        description="Estudiantes en amarillo o rojo según el recálculo diario automático. El verde se asigna manualmente."
        actions={
          <Button
            variant="secondary"
            onClick={recalcular}
            loading={recalculando}
          >
            Recalcular ahora
          </Button>
        }
      />

      <div className="mb-5 flex flex-wrap items-end gap-4">
        <div>
          <label htmlFor="nivel-alerta" className="ui-label">
            Nivel
          </label>
          <select
            id="nivel-alerta"
            value={nivel}
            onChange={(e) => setNivel(e.target.value as typeof nivel)}
            className="ui-control"
          >
            <option value="">Rojo y amarillo</option>
            <option value="ROJO">Solo rojo</option>
            <option value="AMARILLO">Solo amarillo</option>
          </select>
        </div>
      </div>

      {aviso && (
        <FeedbackMessage tone="success" role="status" className="mb-5">
          {aviso}
        </FeedbackMessage>
      )}

      {estado.tipo === "cargando" && <Cargando texto="Cargando alertas..." />}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" &&
        (estado.datos.length === 0 ? (
          <EmptyState title="Sin alertas">
            No hay estudiantes en riesgo con este filtro.
          </EmptyState>
        ) : (
          <div
            className="ui-table-shell"
            role="region"
            aria-label="Alertas de riesgo académico"
            tabIndex={0}
          >
            <table className="ui-table">
              <thead>
                <tr>
                  <th scope="col">Semáforo</th>
                  <th scope="col">Estudiante</th>
                  <th scope="col">Carrera / Cohorte</th>
                  <th scope="col">Motivo</th>
                  <th scope="col">Actualizado</th>
                  <th scope="col">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {estado.datos.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-3">
                      <BadgeSemaforo nivel={a.semaforo} />
                    </td>
                    <td className="px-4 py-3">
                      <Link
                        to={`/coordinador/legajos/${a.id}`}
                        className="ui-text-link font-semibold"
                      >
                        {a.nombre}
                      </Link>
                      <span className="block text-xs text-neutral-500">
                        {a.numeroLegajo} · {a.email}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {a.carrera}
                      <br />
                      {a.cohorte}
                    </td>
                    <td className="min-w-56 px-4 py-3 text-sm text-neutral-700">
                      {motivo(a)}
                    </td>
                    <td className="px-4 py-3 text-xs whitespace-nowrap text-neutral-600">
                      {formatearFechaHora(a.actualizado)}
                    </td>
                    <td className="px-4 py-3">
                      <Button
                        size="sm"
                        variant="success"
                        onClick={() => setSeleccionada(a)}
                      >
                        Asignar verde
                        <span className="sr-only"> a {a.nombre}</span>
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}

      {seleccionada && (
        <ModalVerde
          alerta={seleccionada}
          onClose={() => setSeleccionada(null)}
          onGuardado={() => {
            setAviso(`Se asignó verde a ${seleccionada.nombre}.`);
            recargar();
          }}
        />
      )}
    </PageLayout>
  );
}
