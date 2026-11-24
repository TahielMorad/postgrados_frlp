import { useEffect, useId, useRef, type ReactNode } from "react";

interface ModalProps {
  titulo: string;
  descripcion?: ReactNode;
  onClose: () => void;
  children: ReactNode;
  ancho?: "md" | "lg" | "xl";
}

const anchos = { md: "max-w-lg", lg: "max-w-2xl", xl: "max-w-5xl" };

export function Modal({
  titulo,
  descripcion,
  onClose,
  children,
  ancho = "md",
}: ModalProps) {
  const tituloId = useId();
  const contenedor = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const anterior = document.activeElement as HTMLElement | null;
    contenedor.current?.focus();

    function alPresionar(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", alPresionar);
    return () => {
      window.removeEventListener("keydown", alPresionar);
      anterior?.focus();
    };
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-neutral-950/60 p-4 backdrop-blur-sm"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        ref={contenedor}
        role="dialog"
        aria-modal="true"
        aria-labelledby={tituloId}
        tabIndex={-1}
        className={`w-full ${anchos[ancho]} max-h-[92vh] overflow-y-auto rounded-xl border border-neutral-200 bg-white p-6 shadow-2xl outline-none sm:p-8`}
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2
              id={tituloId}
              className="font-display text-xl font-bold text-neutral-950"
            >
              {titulo}
            </h2>
            {descripcion && (
              <div className="mt-1 text-sm text-neutral-600">{descripcion}</div>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar"
            className="rounded-lg p-1.5 text-neutral-500 hover:bg-neutral-100 hover:text-neutral-800 focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-utn-300"
          >
            ✕
          </button>
        </div>
        <div className="mt-6">{children}</div>
      </div>
    </div>
  );
}
