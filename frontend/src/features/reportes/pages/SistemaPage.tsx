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
  enviarEmailPrueba,
  fetchConfiguracionEmail,
  fetchNotificaciones,
  fetchTareas,
} from "../api/reportesApi";

const ESTADOS_ENVIO: Record<string, string> = {
  ENVIADO: "Enviado por SMTP",
  CONSOLA:
    "Modo consola (no se envió: solo se registró en los logs del backend)",
  ERROR: "Falló el envío por SMTP: revisá la configuración y los logs",
};

/** Configuración de envío y email de prueba (para pasar de consola a SMTP). */
function ConfiguracionEmails({ onEnviado }: { onEnviado: () => void }) {
  const config = useCarga(fetchConfiguracionEmail, []);
  const [destinatario, setDestinatario] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [resultado, setResultado] = useState<{
    tono: "success" | "warning" | "error";
    texto: string;
  } | null>(null);

  async function probar() {
    setEnviando(true);
    setResultado(null);
    try {
      const r = await enviarEmailPrueba(destinatario.trim());
      setResultado({
        tono:
          r.estado === "ENVIADO"
            ? "success"
            : r.estado === "ERROR"
              ? "error"
              : "warning",
        texto: `${r.destinatario}: ${ESTADOS_ENVIO[r.estado] ?? r.estado}`,
      });
      onEnviado();
    } catch (err) {
      setResultado({
        tono: "error",
        texto: mensajeDe(err, "No se pudo enviar el email de prueba."),
      });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="mb-10">
      <h2 className="ui-section-title mb-4">Envío de emails</h2>
      <div className="ui-surface p-5">
        {config.estado.tipo === "ok" && (
          <dl className="mb-4 grid gap-3 text-sm sm:grid-cols-3">
            <div>
              <dt className="font-semibold text-neutral-500">Modo</dt>
              <dd className="font-mono text-neutral-900">
                {config.estado.datos.backend}
              </dd>
            </div>
            <div>
              <dt className="font-semibold text-neutral-500">Servidor SMTP</dt>
              <dd className="font-mono text-neutral-900">
                {config.estado.datos.servidor}
                {config.estado.datos.tls ? " · TLS" : ""}
              </dd>
            </div>
            <div>
              <dt className="font-semibold text-neutral-500">Remitente</dt>
              <dd className="font-mono text-neutral-900">
                {config.estado.datos.remitente}
              </dd>
            </div>
          </dl>
        )}
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-64 flex-1">
            <label htmlFor="email-prueba" className="ui-label">
              Enviar un email de prueba a (vacío: a tu propio correo)
            </label>
            <input
              id="email-prueba"
              type="email"
              value={destinatario}
              onChange={(e) => setDestinatario(e.target.value)}
              className="ui-control"
            />
          </div>
          <Button variant="secondary" loading={enviando} onClick={probar}>
            Enviar email de prueba
          </Button>
        </div>
        {resultado && (
          <FeedbackMessage
            tone={resultado.tono}
            role={resultado.tono === "error" ? "alert" : "status"}
            className="mt-4"
          >
            {resultado.texto}
          </FeedbackMessage>
        )}
      </div>
    </section>
  );
}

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

      <ConfiguracionEmails onEnviado={emails.recargar} />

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
