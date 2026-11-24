import { Button } from "../../../shared/components/Button";
import { formatearFechaHora } from "../../../shared/utils/formato";
import type { DocumentoLegajo } from "../../legajos/types/legajo";
import type { DocumentoId, DocumentoRequerido } from "../types/documento";
import { formatearTamanoArchivo } from "../utils/validarArchivo";

interface DocumentUploadFieldProps {
  documento: DocumentoRequerido;
  subido?: DocumentoLegajo;
  subiendo?: boolean;
  editable?: boolean;
  error?: string;
  onSeleccionar: (documentoId: DocumentoId, archivo: File) => void;
  onVerPdf: (documento: DocumentoLegajo) => void;
}

export function DocumentUploadField({
  documento,
  subido,
  subiendo = false,
  editable = true,
  error,
  onSeleccionar,
  onVerPdf,
}: DocumentUploadFieldProps) {
  const inputId = `archivo-${documento.id}`;
  const errorId = `error-${documento.id}`;
  const descriptionId = `descripcion-${documento.id}`;

  const selector = (texto: string, esReemplazo: boolean) => (
    <label
      className={
        esReemplazo
          ? "ui-button ui-button-secondary ui-button-sm cursor-pointer focus-within:outline-none focus-within:ring-3 focus-within:ring-utn-300 focus-within:ring-offset-2"
          : "mt-4 flex min-h-32 cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-neutral-300 bg-neutral-50/60 px-5 py-8 text-center transition-colors hover:border-utn-500 hover:bg-utn-50 focus-within:border-utn-600 focus-within:bg-utn-50 focus-within:outline-none focus-within:ring-3 focus-within:ring-utn-200 sm:px-6"
      }
    >
      <span className={esReemplazo ? undefined : "font-semibold text-utn-800"}>
        {texto}
      </span>
      {!esReemplazo && (
        <span className="mt-1 text-sm text-neutral-600">
          Solo PDF, hasta 5 MB
        </span>
      )}
      <input
        id={inputId}
        type="file"
        accept="application/pdf,.pdf"
        className="sr-only"
        disabled={subiendo}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${descriptionId} ${errorId}` : descriptionId}
        onClick={(event) => {
          event.currentTarget.value = "";
        }}
        onChange={(event) => {
          const archivo = event.target.files?.[0];
          if (archivo) onSeleccionar(documento.id, archivo);
        }}
      />
    </label>
  );

  return (
    <article
      className={
        error
          ? "rounded-lg border-2 border-red-500 bg-red-50/40 p-4 shadow-xs sm:p-5"
          : "rounded-lg border border-neutral-200 bg-white p-4 shadow-xs sm:p-5"
      }
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-display text-lg font-bold text-neutral-950">
              {documento.nombre}
            </h3>
            <span className="rounded-full border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-800">
              Obligatorio
            </span>
          </div>
          <p id={descriptionId} className="mt-1 text-sm text-neutral-600">
            {documento.descripcion}
          </p>
        </div>

        <span
          aria-live="polite"
          className={
            subiendo
              ? "rounded-full border border-utn-200 bg-utn-50 px-3 py-1 text-sm font-semibold text-utn-900"
              : subido
                ? "rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-sm font-semibold text-emerald-800"
                : error
                  ? "rounded-full border border-red-200 bg-red-50 px-3 py-1 text-sm font-semibold text-red-800"
                  : "rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-sm font-semibold text-amber-900"
          }
        >
          {subiendo ? "Subiendo…" : subido ? "Cargado" : "Pendiente"}
        </span>
      </div>

      {subido ? (
        <div className="mt-4 rounded-lg border border-neutral-200 bg-neutral-50 p-4">
          <p className="text-sm font-semibold break-all text-neutral-900">
            {subido.nombreOriginal}
          </p>
          <p className="mt-1 text-sm text-neutral-600">
            {subido.tamanioBytes
              ? formatearTamanoArchivo(subido.tamanioBytes)
              : ""}
            {" · "}
            {formatearFechaHora(subido.fechaSubida)}
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Button
              type="button"
              onClick={() => onVerPdf(subido)}
              variant="secondary"
              size="sm"
            >
              Ver PDF
            </Button>
            {editable && selector("Reemplazar", true)}
          </div>
        </div>
      ) : editable ? (
        selector("Seleccionar archivo PDF", false)
      ) : null}

      {error && (
        <p id={errorId} role="alert" className="ui-error">
          {error}
        </p>
      )}
    </article>
  );
}
