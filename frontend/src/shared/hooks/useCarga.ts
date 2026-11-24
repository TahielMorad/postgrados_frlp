import { useCallback, useEffect, useState } from "react";
import { mensajeDe } from "../api/client";

export type EstadoCarga<T> =
  | { tipo: "cargando" }
  | { tipo: "error"; mensaje: string }
  | { tipo: "ok"; datos: T };

/**
 * Ejecuta `cargar` al montar y cada vez que cambian `deps`.
 * Devuelve el estado y una función `recargar`.
 */
export function useCarga<T>(
  cargar: (signal: AbortSignal) => Promise<T>,
  deps: unknown[],
) {
  const [estado, setEstado] = useState<EstadoCarga<T>>({ tipo: "cargando" });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    cargar(controller.signal)
      .then((datos) => {
        if (!controller.signal.aborted) setEstado({ tipo: "ok", datos });
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setEstado({
          tipo: "error",
          mensaje: mensajeDe(err, "No se pudieron cargar los datos."),
        });
      });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, version]);

  const recargar = useCallback(() => setVersion((v) => v + 1), []);

  return { estado, recargar, setEstado };
}
