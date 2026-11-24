import { useEffect, useState } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Cargando } from "../../../shared/components/Cargando";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { Modal } from "../../../shared/components/Modal";
import { descargarDocumento } from "../api/documentosApi";

interface VisorPdfProps {
  documentoId: string;
  titulo: string;
  legajoToken?: string | null;
  onClose: () => void;
}

/** Vista previa del documento (RF-CORE-002) obtenida por el endpoint autenticado. */
export function VisorPdf({
  documentoId,
  titulo,
  legajoToken,
  onClose,
}: VisorPdfProps) {
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let objectUrl: string | null = null;
    let activo = true;
    descargarDocumento(documentoId, legajoToken)
      .then((blob) => {
        if (!activo) return;
        objectUrl = URL.createObjectURL(
          new Blob([blob], { type: "application/pdf" }),
        );
        setUrl(objectUrl);
      })
      .catch((err) => {
        if (activo) setError(mensajeDe(err, "No se pudo abrir el documento."));
      });
    return () => {
      activo = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [documentoId, legajoToken]);

  return (
    <Modal titulo={titulo} onClose={onClose} ancho="xl">
      {error && (
        <FeedbackMessage tone="error" role="alert">
          {error}
        </FeedbackMessage>
      )}
      {!error && !url && <Cargando texto="Abriendo documento..." />}
      {url && (
        <div className="space-y-3">
          <iframe
            src={url}
            title={`Vista previa: ${titulo}`}
            className="h-[70vh] w-full rounded-lg border border-neutral-200"
          />
          <a
            href={url}
            download={`${titulo}.pdf`}
            className="ui-button ui-button-secondary ui-button-sm"
          >
            Descargar
          </a>
        </div>
      )}
    </Modal>
  );
}
