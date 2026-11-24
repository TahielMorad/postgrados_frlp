import { useState } from "react";
import { useParams } from "react-router";
import { mensajeDe } from "../../../shared/api/client";
import { useAuth } from "../../../shared/auth/AuthContext";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import {
  EmptyState,
  FeedbackMessage,
} from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import {
  formatearFecha,
  formatearPorcentaje,
} from "../../../shared/utils/formato";
import {
  cambiarFechaClase,
  cargarNota,
  eliminarClase,
  fetchPlanilla,
  marcarAsistencia,
  registrarClase,
} from "../api/docenteApi";
import { BadgeCursada } from "../components/BadgeCursada";
import type { FilaPlanilla, Planilla } from "../types/docente";

// RF-DOC-003: 1 a 10 con hasta 1 decimal (acepta coma).
const NOTA_VALIDA = /^(10([.,]0)?|[1-9]([.,]\d)?)$/;
const MENSAJE_NOTA =
  "La nota debe ser un número entre 1 y 10 con hasta 1 decimal (ej: 7 o 7.5)";

function CeldaNota({
  fila,
  onGuardar,
}: {
  fila: FilaPlanilla;
  onGuardar: (valor: string) => Promise<string | null>;
}) {
  const inicial = fila.nota === null ? "" : String(fila.nota);
  const [valor, setValor] = useState(inicial);
  const [error, setError] = useState<string | null>(null);
  const [estado, setEstado] = useState<"idle" | "guardando" | "ok">("idle");
  const id = `nota-${fila.legajoId}`;

  async function guardar() {
    const texto = valor.trim();
    if (texto === inicial) return;
    if (texto && !NOTA_VALIDA.test(texto)) {
      setError(MENSAJE_NOTA);
      return;
    }
    setError(null);
    setEstado("guardando");
    const fallo = await onGuardar(texto);
    setEstado(fallo ? "idle" : "ok");
    setError(fallo);
  }

  return (
    <div className="min-w-28">
      <label htmlFor={id} className="sr-only">
        Nota final de {fila.apellido}, {fila.nombre}
      </label>
      <input
        id={id}
        inputMode="decimal"
        value={valor}
        onChange={(e) => {
          setValor(e.target.value);
          setEstado("idle");
        }}
        onBlur={guardar}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.currentTarget.blur();
        }}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`ui-control w-20 ${error ? "ui-control-error" : ""}`}
        placeholder="—"
      />
      <span aria-live="polite" className="ml-2 text-xs text-neutral-500">
        {estado === "guardando"
          ? "Guardando…"
          : estado === "ok"
            ? "Guardado"
            : ""}
      </span>
      {error && (
        <p id={`${id}-error`} role="alert" className="ui-error max-w-56">
          {error}
        </p>
      )}
    </div>
  );
}

export function PlanillaPage() {
  const { id = "" } = useParams();
  const { tieneRol } = useAuth();
  const { estado, recargar, setEstado } = useCarga(
    (s) => fetchPlanilla(id, s),
    [id],
  );
  const [error, setError] = useState<string | null>(null);
  const [pendientes, setPendientes] = useState<Record<string, boolean>>({});
  const [registrando, setRegistrando] = useState(false);

  function actualizarFila(legajoId: string, cambio: Partial<FilaPlanilla>) {
    setEstado((actual) => {
      if (actual.tipo !== "ok") return actual;
      const datos: Planilla = {
        ...actual.datos,
        estudiantes: actual.datos.estudiantes.map((f) =>
          f.legajoId === legajoId ? { ...f, ...cambio } : f,
        ),
      };
      return { tipo: "ok", datos };
    });
  }

  async function alternarAsistencia(fila: FilaPlanilla, claseId: string) {
    const clave = `${claseId}:${fila.legajoId}`;
    const presente = !fila.asistencias[claseId];
    setError(null);
    // Autosave optimista (NFR-P02): se marca al instante y se confirma.
    actualizarFila(fila.legajoId, {
      asistencias: { ...fila.asistencias, [claseId]: presente },
    });
    setPendientes((p) => ({ ...p, [clave]: true }));
    try {
      const r = await marcarAsistencia(claseId, fila.legajoId, presente);
      actualizarFila(fila.legajoId, {
        porcentaje: r.porcentaje,
        presentes: r.presentes,
        estado: r.estado,
      });
    } catch (err) {
      actualizarFila(fila.legajoId, {
        asistencias: { ...fila.asistencias, [claseId]: !presente },
      });
      setError(mensajeDe(err, "No se pudo guardar la asistencia."));
    } finally {
      setPendientes((p) => ({ ...p, [clave]: false }));
    }
  }

  async function nuevaClase() {
    setRegistrando(true);
    setError(null);
    try {
      await registrarClase(id);
      recargar();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo registrar la clase."));
    } finally {
      setRegistrando(false);
    }
  }

  async function editarFecha(claseId: string, fecha: string) {
    if (!fecha) return;
    try {
      await cambiarFechaClase(claseId, fecha);
      recargar();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo cambiar la fecha."));
    }
  }

  async function borrarClase(claseId: string, fecha: string) {
    if (!window.confirm(`¿Eliminar la clase del ${formatearFecha(fecha)}?`))
      return;
    try {
      await eliminarClase(claseId);
      recargar();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo eliminar la clase."));
    }
  }

  async function guardarNota(fila: FilaPlanilla, valor: string) {
    try {
      const r = await cargarNota(id, fila.legajoId, valor);
      actualizarFila(fila.legajoId, {
        nota: r.nota,
        estado: r.estado,
        porcentaje: r.porcentaje,
      });
      return null;
    } catch (err) {
      return mensajeDe(err, "No se pudo guardar la nota.");
    }
  }

  const volver = tieneRol("COORDINADOR")
    ? { to: "/coordinador/seminarios", texto: "Volver a seminarios" }
    : { to: "/docente", texto: "Volver a mis seminarios" };

  if (estado.tipo !== "ok") {
    return (
      <PageLayout width="wide">
        <PageHeader
          backTo={volver.to}
          backLabel={volver.texto}
          title="Planilla"
        />
        {estado.tipo === "cargando" ? (
          <Cargando texto="Cargando planilla..." />
        ) : (
          <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
        )}
      </PageLayout>
    );
  }

  const { seminario, clases, clasesDictadas, estudiantes } = estado.datos;

  return (
    <PageLayout width="wide">
      <PageHeader
        backTo={volver.to}
        backLabel={volver.texto}
        eyebrow={`${seminario.carrera ?? ""} · ${seminario.cohorte ?? ""}`}
        title={seminario.nombre}
        description={`Clases dictadas: ${clasesDictadas}. Límite de actas: ${formatearFecha(seminario.fechaLimiteActas)}. Los cambios se guardan automáticamente.`}
        actions={
          <Button onClick={nuevaClase} loading={registrando}>
            Registrar clase
          </Button>
        }
      />

      {error && (
        <FeedbackMessage tone="error" role="alert" className="mb-5">
          {error}
        </FeedbackMessage>
      )}

      {estudiantes.length === 0 ? (
        <EmptyState title="Sin estudiantes inscriptos">
          Cuando haya estudiantes activos de esta carrera y cohorte, aparecerán
          acá.
        </EmptyState>
      ) : (
        <div
          className="ui-table-shell"
          role="region"
          aria-label="Planilla de asistencia y notas"
          tabIndex={0}
        >
          <table className="ui-table">
            <thead>
              <tr>
                <th scope="col" className="sticky left-0 z-10 bg-neutral-50">
                  Estudiante
                </th>
                {clases.map((c, i) => (
                  <th scope="col" key={c.id} className="min-w-36">
                    <span className="block text-xs text-neutral-500">
                      Clase {i + 1}
                    </span>
                    <label htmlFor={`fecha-${c.id}`} className="sr-only">
                      Fecha de la clase {i + 1}
                    </label>
                    <input
                      id={`fecha-${c.id}`}
                      type="date"
                      defaultValue={c.fecha}
                      onBlur={(e) =>
                        e.target.value !== c.fecha &&
                        editarFecha(c.id, e.target.value)
                      }
                      className="mt-1 w-full rounded border border-neutral-300 px-1.5 py-1 text-xs font-normal"
                    />
                    <button
                      type="button"
                      onClick={() => borrarClase(c.id, c.fecha)}
                      className="mt-1 text-xs font-semibold text-red-700 hover:underline"
                    >
                      Eliminar<span className="sr-only"> clase {i + 1}</span>
                    </button>
                  </th>
                ))}
                <th scope="col">Asistencia</th>
                <th scope="col">Nota final</th>
                <th scope="col">Estado</th>
              </tr>
            </thead>
            <tbody>
              {estudiantes.map((fila) => (
                <tr key={fila.legajoId}>
                  <th
                    scope="row"
                    className="sticky left-0 z-10 bg-white px-4 py-3 text-left whitespace-nowrap"
                  >
                    <span className="font-semibold text-neutral-950">
                      {fila.apellido}, {fila.nombre}
                    </span>
                    <span className="block text-xs font-normal text-neutral-500">
                      {fila.numeroLegajo ?? "—"}
                    </span>
                  </th>
                  {clases.map((c) => {
                    const presente = Boolean(fila.asistencias[c.id]);
                    const clave = `${c.id}:${fila.legajoId}`;
                    return (
                      <td key={c.id} className="px-4 py-3 text-center">
                        <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold">
                          <input
                            type="checkbox"
                            className="ui-checkbox"
                            checked={presente}
                            disabled={pendientes[clave]}
                            onChange={() => alternarAsistencia(fila, c.id)}
                          />
                          <span
                            className={
                              presente ? "text-emerald-800" : "text-neutral-500"
                            }
                          >
                            {presente ? "Presente" : "Ausente"}
                          </span>
                          <span className="sr-only">
                            {" "}
                            {fila.apellido} el {formatearFecha(c.fecha)}
                          </span>
                        </label>
                      </td>
                    );
                  })}
                  <td className="px-4 py-3 font-semibold whitespace-nowrap">
                    {formatearPorcentaje(fila.porcentaje)}
                    <span className="block text-xs font-normal text-neutral-500">
                      {fila.presentes}/{clasesDictadas}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <CeldaNota
                      fila={fila}
                      onGuardar={(v) => guardarNota(fila, v)}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <BadgeCursada estado={fila.estado} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-4 text-sm text-neutral-600">
        Aprobado = nota ≥ 4 y asistencia ≥ 75%. Una nota menor a 4 desaprueba el
        seminario independientemente de la asistencia.
      </p>
    </PageLayout>
  );
}
