import type { EstadoCursada } from "../types/docente";

const estilos: Record<EstadoCursada, string> = {
  CURSANDO: "border-neutral-300 bg-neutral-100 text-neutral-800",
  APROBADO: "border-emerald-300 bg-emerald-50 text-emerald-900",
  DESAPROBADO: "border-red-300 bg-red-50 text-red-900",
};

const textos: Record<EstadoCursada, string> = {
  CURSANDO: "Cursando",
  APROBADO: "Aprobado",
  DESAPROBADO: "Desaprobado",
};

export function BadgeCursada({ estado }: { estado: EstadoCursada }) {
  return (
    <span
      className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-semibold whitespace-nowrap ${estilos[estado]}`}
    >
      {textos[estado]}
    </span>
  );
}
