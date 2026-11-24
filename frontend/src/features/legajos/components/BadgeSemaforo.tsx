import type { NivelSemaforo } from "../types/legajo";

const estilos: Record<NivelSemaforo, { clase: string; texto: string }> = {
  VERDE: {
    clase: "border-emerald-300 bg-emerald-50 text-emerald-900",
    texto: "Verde",
  },
  AMARILLO: {
    clase: "border-amber-300 bg-amber-50 text-amber-950",
    texto: "Amarillo",
  },
  ROJO: { clase: "border-red-300 bg-red-50 text-red-900", texto: "Rojo" },
};

const puntos: Record<NivelSemaforo, string> = {
  VERDE: "bg-emerald-600",
  AMARILLO: "bg-amber-500",
  ROJO: "bg-red-600",
};

export function BadgeSemaforo({ nivel }: { nivel: NivelSemaforo }) {
  const estilo = estilos[nivel] ?? estilos.VERDE;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold whitespace-nowrap ${estilo.clase}`}
    >
      <span
        aria-hidden="true"
        className={`h-2 w-2 rounded-full ${puntos[nivel] ?? puntos.VERDE}`}
      />
      <span>
        <span className="sr-only">Semáforo </span>
        {estilo.texto}
      </span>
    </span>
  );
}
