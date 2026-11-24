import { Button } from "./Button";
import { FeedbackMessage } from "./FeedbackMessage";

export function Cargando({ texto = "Cargando..." }: { texto?: string }) {
  return (
    <div
      role="status"
      className="flex h-32 items-center justify-center gap-3 rounded-lg border border-neutral-200 bg-white"
    >
      <span
        aria-hidden="true"
        className="h-4 w-4 animate-spin rounded-full border-2 border-utn-600 border-r-transparent motion-reduce:animate-none"
      />
      <p className="text-sm font-semibold text-neutral-600">{texto}</p>
    </div>
  );
}

export function ErrorCarga({
  mensaje,
  onReintentar,
}: {
  mensaje: string;
  onReintentar?: () => void;
}) {
  return (
    <FeedbackMessage
      tone="error"
      role="alert"
      className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
    >
      <p>{mensaje}</p>
      {onReintentar && (
        <Button variant="secondary" size="sm" onClick={onReintentar}>
          Reintentar
        </Button>
      )}
    </FeedbackMessage>
  );
}
