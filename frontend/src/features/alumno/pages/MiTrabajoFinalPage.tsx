import { useRef, useState, type FormEvent } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import {
  EmptyState,
  FeedbackMessage,
} from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import { formatearFecha } from "../../../shared/utils/formato";
import {
  formatearTamanoArchivo,
  validarArchivoPdf,
} from "../../documentos/utils/validarArchivo";
import {
  fetchMiTrabajoFinal,
  subirEntrega,
} from "../../graduacion/api/entregasApi";
import { HistorialEntregas } from "../../graduacion/components/HistorialEntregas";
import type { MiTrabajoFinal } from "../../graduacion/types/graduacion";

function FormularioEntrega({
  proximaVersion,
  onSubida,
}: {
  proximaVersion: number;
  onSubida: (mensaje: string) => void;
}) {
  const inputArchivo = useRef<HTMLInputElement>(null);
  const [archivo, setArchivo] = useState<File | null>(null);
  const [comentario, setComentario] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [subiendo, setSubiendo] = useState(false);

  function seleccionar(seleccionado: File | undefined) {
    setError(null);
    if (!seleccionado) {
      setArchivo(null);
      return;
    }
    // Se valida antes de transferir (mismas reglas que la documentación).
    const problema = validarArchivoPdf(seleccionado);
    if (problema) {
      setError(problema);
      setArchivo(null);
      if (inputArchivo.current) inputArchivo.current.value = "";
      return;
    }
    setArchivo(seleccionado);
  }

  async function enviar(e: FormEvent) {
    e.preventDefault();
    if (!archivo) {
      setError("Seleccioná el PDF de tu trabajo final.");
      inputArchivo.current?.focus();
      return;
    }
    setSubiendo(true);
    setError(null);
    try {
      const respuesta = await subirEntrega(archivo, comentario);
      onSubida(respuesta.mensaje);
    } catch (err) {
      setError(mensajeDe(err, "No se pudo subir el archivo."));
    } finally {
      setSubiendo(false);
    }
  }

  return (
    <form onSubmit={enviar} className="ui-form-card space-y-5" noValidate>
      <h2 className="ui-section-title">Subir versión {proximaVersion}</h2>
      <div>
        <label htmlFor="entrega-archivo" className="ui-label">
          Archivo PDF (máximo 5MB) *
        </label>
        <input
          ref={inputArchivo}
          id="entrega-archivo"
          type="file"
          accept="application/pdf,.pdf"
          onChange={(e) => seleccionar(e.target.files?.[0])}
          aria-invalid={Boolean(error)}
          aria-describedby="entrega-archivo-ayuda"
          className="ui-control"
        />
        <p id="entrega-archivo-ayuda" className="ui-help">
          {archivo
            ? `${archivo.name} · ${formatearTamanoArchivo(archivo.size)}`
            : "La Comisión de Posgrado recibe un aviso por email cuando subís una versión."}
        </p>
      </div>
      <div>
        <label htmlFor="entrega-comentario" className="ui-label">
          Comentario para el CPR (opcional)
        </label>
        <textarea
          id="entrega-comentario"
          rows={3}
          maxLength={1000}
          value={comentario}
          onChange={(e) => setComentario(e.target.value)}
          className="ui-control"
          placeholder="Por ejemplo: qué cambiaste respecto de la versión anterior."
        />
      </div>
      {error && (
        <FeedbackMessage tone="error" role="alert">
          {error}
        </FeedbackMessage>
      )}
      <div className="flex justify-end">
        <Button type="submit" loading={subiendo}>
          Enviar al CPR
        </Button>
      </div>
    </form>
  );
}

function DatosTrabajo({ datos }: { datos: MiTrabajoFinal }) {
  const tf = datos.trabajoFinal;
  if (!tf) return null;
  return (
    <section className="ui-surface p-5 sm:p-6" aria-labelledby="datos-tf">
      <p className="ui-eyebrow mb-1">{tf.tipo === "TFI" ? "TFI" : "Tesis"}</p>
      <h2
        id="datos-tf"
        className="font-display text-xl font-bold text-neutral-950"
      >
        {tf.titulo}
      </h2>
      <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
        <div>
          <dt className="font-semibold text-neutral-500">Dirección</dt>
          <dd className="text-neutral-900">
            {tf.director ?? "Sin asignar"}
            {tf.codirector && (
              <span className="block text-xs text-neutral-600">
                Co: {tf.codirector}
              </span>
            )}
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-neutral-500">Legajo</dt>
          <dd className="text-neutral-900">
            {datos.legajo.numeroLegajo ?? "—"}
            <span className="block text-xs text-neutral-600">
              {datos.legajo.carrera}
            </span>
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-neutral-500">Aprobación CPR</dt>
          <dd className="text-neutral-900">
            {formatearFecha(tf.fechaAprobacionCpr)}
            {tf.numeroResolucion && (
              <span className="block text-xs text-neutral-600">
                Res. {tf.numeroResolucion}
              </span>
            )}
          </dd>
        </div>
      </dl>
    </section>
  );
}

/** El alumno sube las versiones de su trabajo final y ve las correcciones del CPR. */
export function MiTrabajoFinalPage() {
  const { estado, recargar } = useCarga(fetchMiTrabajoFinal, []);
  const [aviso, setAviso] = useState<string | null>(null);

  return (
    <PageLayout width="content">
      <PageHeader
        eyebrow="Seguimiento de graduación"
        title="Mi trabajo final"
        description="Subí cada versión de tu TFI o tesis y consultá la devolución de la Comisión de Posgrado Regional (CPR)."
      />

      {aviso && (
        <FeedbackMessage tone="success" role="status" className="mb-5">
          {aviso}
        </FeedbackMessage>
      )}

      {estado.tipo === "cargando" && (
        <Cargando texto="Cargando tu trabajo final..." />
      )}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" && (
        <div className="space-y-6">
          {estado.datos.trabajoFinal ? (
            <DatosTrabajo datos={estado.datos} />
          ) : (
            <EmptyState title="Tu trabajo final todavía no está registrado">
              {estado.datos.motivoNoPuedeEntregar}
            </EmptyState>
          )}

          {estado.datos.puedeEntregar ? (
            <FormularioEntrega
              proximaVersion={(estado.datos.entregas[0]?.version ?? 0) + 1}
              onSubida={(mensaje) => {
                setAviso(mensaje);
                recargar();
              }}
            />
          ) : (
            estado.datos.trabajoFinal &&
            estado.datos.motivoNoPuedeEntregar && (
              <FeedbackMessage tone="info">
                {estado.datos.motivoNoPuedeEntregar}
              </FeedbackMessage>
            )
          )}

          {estado.datos.entregas.length > 0 && (
            <section aria-labelledby="historial-entregas">
              <h2 id="historial-entregas" className="ui-section-title mb-4">
                Historial de entregas
              </h2>
              <HistorialEntregas entregas={estado.datos.entregas} />
            </section>
          )}
        </div>
      )}
    </PageLayout>
  );
}
