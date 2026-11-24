import { useState } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { exportarLegajosExcel } from "../api/legajosApi";
import type { FiltrosLegajo } from "../types/legajo";

interface ExportarLegajosButtonProps {
  filtros: FiltrosLegajo;
  deshabilitado?: boolean;
}

/** RF-CORE-004 / RF-REP-002: el Excel lo genera el backend con formato. */
export function ExportarLegajosButton({
  filtros,
  deshabilitado,
}: ExportarLegajosButtonProps) {
  const [exportando, setExportando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function exportar() {
    setExportando(true);
    setError(null);
    try {
      await exportarLegajosExcel(filtros);
    } catch (err) {
      setError(mensajeDe(err, "No se pudo generar el archivo Excel."));
    } finally {
      setExportando(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-2">
      <Button
        type="button"
        onClick={exportar}
        disabled={deshabilitado}
        loading={exportando}
        variant="secondary"
      >
        {exportando ? "Generando Excel…" : "Exportar Excel"}
      </Button>
      {error && (
        <FeedbackMessage role="alert" tone="error" className="max-w-sm">
          {error}
        </FeedbackMessage>
      )}
    </div>
  );
}
