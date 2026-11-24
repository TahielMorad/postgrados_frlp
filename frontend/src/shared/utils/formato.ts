const formatoFecha = new Intl.DateTimeFormat("es-AR", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "UTC",
});

const formatoFechaHora = new Intl.DateTimeFormat("es-AR", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

/** "2026-04-01" o ISO completo -> "01/04/2026". */
export function formatearFecha(fecha: string | null | undefined): string {
  if (!fecha) return "—";
  const soloFecha = fecha.length === 10 ? `${fecha}T00:00:00Z` : fecha;
  const valor = new Date(soloFecha);
  return Number.isNaN(valor.getTime()) ? fecha : formatoFecha.format(valor);
}

export function formatearFechaHora(fecha: string | null | undefined): string {
  if (!fecha) return "—";
  // El backend guarda UTC sin zona: se marca como UTC para mostrar hora local.
  const valor = new Date(
    /[zZ]|[+-]\d\d:\d\d$/.test(fecha) ? fecha : `${fecha}Z`,
  );
  return Number.isNaN(valor.getTime()) ? fecha : formatoFechaHora.format(valor);
}

export function formatearPorcentaje(valor: number | null | undefined): string {
  return valor === null || valor === undefined ? "—" : `${valor}%`;
}

export function hoyIso(): string {
  const ahora = new Date();
  const local = new Date(ahora.getTime() - ahora.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 10);
}
