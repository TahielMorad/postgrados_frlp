import { useState } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import { formatearFechaHora } from "../../../shared/utils/formato";
import {
  ejecutarTarea,
  fetchNotificaciones,
  fetchTareas,
} from "../api/reportesApi";

/** Tareas programadas (corren solas cada madrugada) y registro de emails. */
export function SistemaPage() {
  const tareas = useCarga(fetchTareas, []);
  const emails = useCarga(fetchNotificaciones, []);
  const [corriendo, setCorriendo] = useState<string | null>(null);
  const [resultado, setResultado] = useState<string | null>(null);

  async function correr(nombre: string) {
    setCorriendo(nombre);
    setResultado(null);
    try {
      const r = await ejecutarTarea(nombre);
      setResultado(`${nombre}: ${JSON.stringify(r.resultado)}`);
      emails.recargar();
    } catch (err) {
      setResultado(mensajeDe(err, "La tarea falló."));
    } finally {
      setCorriendo(null);
    }
  }

  return (
    <PageLayout width="wide">
      <PageHeader
        eyebrow="Operación"
        title="Tareas automáticas y notificaciones"
        description="Las tareas se ejecutan solas todos los días. Acá podés correrlas a mano y ver los emails enviados."
      />

      <section className="mb-10">
        <h2 className="ui-section-title mb-4">Tareas diarias</h2>
        {resultado && (
          <FeedbackMessage tone="info" role="status" className="mb-4">
            {resultado}
          </FeedbackMessage>
        )}
        {tareas.estado.tipo === "cargando" && <Cargando />}
        {tareas.estado.tipo === "error" && (
          <ErrorCarga
            mensaje={tareas.estado.mensaje}
            onReintentar={tareas.recargar}
          />
        )}
        {tareas.estado.tipo === "ok" && (
          <ul className="grid gap-4 md:grid-cols-2">
            {tareas.estado.datos.map((t) => (
              <li key={t.nombre} className="ui-surface flex flex-col gap-3 p-5">
                <p className="font-mono text-sm font-semibold text-neutral-900">
                  {t.nombre}
                </p>
                <p className="text-sm text-neutral-600">
                  {t.descripcion || "Sin descripción."}
                </p>
                <Button
                  size="sm"
                  variant="secondary"
                  className="self-start"
                  loading={corriendo === t.nombre}
                  onClick={() => correr(t.nombre)}
                >
                  Ejecutar ahora
                </Button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h2 className="ui-section-title mb-4">Últimos emails enviados</h2>
        {emails.estado.tipo === "cargando" && <Cargando />}
        {emails.estado.tipo === "error" && (
          <ErrorCarga
            mensaje={emails.estado.mensaje}
            onReintentar={emails.recargar}
          />
        )}
        {emails.estado.tipo === "ok" && (
          <div
            className="ui-table-shell"
            role="region"
            aria-label="Emails enviados"
            tabIndex={0}
          >
            <table className="ui-table">
              <thead>
                <tr>
                  <th scope="col">Fecha</th>
                  <th scope="col">Tipo</th>
                  <th scope="col">Destinatario</th>
                  <th scope="col">Asunto</th>
                  <th scope="col">Estado</th>
                </tr>
              </thead>
              <tbody>
                {emails.estado.datos.map((n) => (
                  <tr key={n.id}>
                    <td className="px-4 py-3 text-xs whitespace-nowrap">
                      {formatearFechaHora(n.fecha)}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">{n.tipo}</td>
                    <td className="px-4 py-3 text-sm">{n.destinatario}</td>
                    <td
                      className="min-w-64 px-4 py-3 text-sm"
                      title={n.cuerpo ?? undefined}
                    >
                      {n.asunto}
                    </td>
                    <td className="px-4 py-3 text-xs">{n.estado}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </PageLayout>
  );
}
