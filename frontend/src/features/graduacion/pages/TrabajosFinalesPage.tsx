import { useState, type FormEvent } from "react";
import { mensajeDe } from "../../../shared/api/client";
import { useAuth } from "../../../shared/auth/AuthContext";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import {
  EmptyState,
  FeedbackMessage,
} from "../../../shared/components/FeedbackMessage";
import { Modal } from "../../../shared/components/Modal";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import { formatearFecha } from "../../../shared/utils/formato";
import {
  actualizarTrabajoFinal,
  crearTrabajoFinal,
  fetchEstudiantesSinTrabajo,
  fetchTrabajosFinales,
  registrarAvance,
} from "../api/graduacionApi";
import { ModalEntregas } from "../components/EntregasTrabajo";
import { BadgeEntrega } from "../components/HistorialEntregas";
import type { TrabajoFinal, TrabajoFinalForm } from "../types/graduacion";

const vacio: TrabajoFinalForm = {
  tipo: "TFI",
  titulo: "",
  director: null,
  codirector: null,
  fechaAprobacionCpr: null,
  numeroResolucion: null,
};

function Campo({
  id,
  etiqueta,
  valor,
  onChange,
  tipo = "text",
  requerido = false,
}: {
  id: string;
  etiqueta: string;
  valor: string | null;
  onChange: (v: string | null) => void;
  tipo?: string;
  requerido?: boolean;
}) {
  return (
    <div>
      <label htmlFor={id} className="ui-label">
        {etiqueta}
        {requerido ? " *" : ""}
      </label>
      <input
        id={id}
        type={tipo}
        required={requerido}
        value={valor ?? ""}
        onChange={(e) => onChange(e.target.value || null)}
        className="ui-control"
      />
    </div>
  );
}

function FormularioTrabajo({
  trabajo,
  onGuardado,
  onCancelar,
}: {
  trabajo: TrabajoFinal | null;
  onGuardado: () => void;
  onCancelar: () => void;
}) {
  const [form, setForm] = useState<TrabajoFinalForm>(
    trabajo
      ? {
          tipo: trabajo.tipo,
          titulo: trabajo.titulo,
          director: trabajo.director,
          codirector: trabajo.codirector,
          fechaAprobacionCpr: trabajo.fechaAprobacionCpr,
          numeroResolucion: trabajo.numeroResolucion,
        }
      : vacio,
  );
  const [legajoId, setLegajoId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);
  const estudiantes = useCarga(
    (s) => (trabajo ? Promise.resolve([]) : fetchEstudiantesSinTrabajo(s)),
    [trabajo],
  );

  function campo<K extends keyof TrabajoFinalForm>(
    k: K,
    v: TrabajoFinalForm[K],
  ) {
    setForm((f) => ({ ...f, [k]: v }));
  }

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setGuardando(true);
    setError(null);
    try {
      if (trabajo) await actualizarTrabajoFinal(trabajo.id, form);
      else await crearTrabajoFinal({ ...form, legajoId });
      onGuardado();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo guardar el trabajo final."));
    } finally {
      setGuardando(false);
    }
  }

  const lista =
    estudiantes.estado.tipo === "ok" ? estudiantes.estado.datos : [];

  return (
    <form onSubmit={guardar} className="grid gap-4 sm:grid-cols-2">
      {!trabajo && (
        <div className="sm:col-span-2">
          <label htmlFor="tf-estudiante" className="ui-label">
            Estudiante *
          </label>
          <select
            id="tf-estudiante"
            required
            value={legajoId}
            onChange={(e) => {
              setLegajoId(e.target.value);
              const elegido = lista.find((x) => x.id === e.target.value);
              campo(
                "tipo",
                elegido?.tipoCarrera === "ESPECIALIZACION" ? "TFI" : "TESIS",
              );
            }}
            className="ui-control"
          >
            <option value="">Seleccioná un estudiante</option>
            {lista.map((x) => (
              <option key={x.id} value={x.id}>
                {x.nombre} — {x.carrera}
              </option>
            ))}
          </select>
          {estudiantes.estado.tipo === "error" && (
            <p className="ui-error">{estudiantes.estado.mensaje}</p>
          )}
        </div>
      )}
      <div>
        <label htmlFor="tf-tipo" className="ui-label">
          Tipo *
        </label>
        <select
          id="tf-tipo"
          value={form.tipo}
          onChange={(e) =>
            campo("tipo", e.target.value as TrabajoFinalForm["tipo"])
          }
          className="ui-control"
        >
          <option value="TFI">TFI (Especialización)</option>
          <option value="TESIS">Tesis (Maestría / Doctorado)</option>
        </select>
      </div>
      <Campo
        id="tf-director"
        etiqueta="Director/a"
        valor={form.director}
        onChange={(v) => campo("director", v)}
      />
      <div className="sm:col-span-2">
        <Campo
          id="tf-titulo"
          etiqueta="Título"
          requerido
          valor={form.titulo}
          onChange={(v) => campo("titulo", v ?? "")}
        />
      </div>
      <Campo
        id="tf-codirector"
        etiqueta="Codirector/a"
        valor={form.codirector}
        onChange={(v) => campo("codirector", v)}
      />
      <Campo
        id="tf-fecha"
        etiqueta="Fecha de aprobación CPR"
        tipo="date"
        valor={form.fechaAprobacionCpr}
        onChange={(v) => campo("fechaAprobacionCpr", v)}
      />
      <Campo
        id="tf-resolucion"
        etiqueta="Número de resolución"
        valor={form.numeroResolucion}
        onChange={(v) => campo("numeroResolucion", v)}
      />
      {error && (
        <FeedbackMessage tone="error" role="alert" className="sm:col-span-2">
          {error}
        </FeedbackMessage>
      )}
      <div className="flex justify-end gap-3 border-t border-neutral-200 pt-4 sm:col-span-2">
        <Button type="button" variant="secondary" onClick={onCancelar}>
          Cancelar
        </Button>
        <Button type="submit" loading={guardando}>
          Guardar
        </Button>
      </div>
    </form>
  );
}

function FormularioAvance({
  trabajo,
  onGuardado,
}: {
  trabajo: TrabajoFinal;
  onGuardado: () => void;
}) {
  const [descripcion, setDescripcion] = useState("");
  const [fecha, setFecha] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setGuardando(true);
    setError(null);
    try {
      await registrarAvance(trabajo.id, descripcion, fecha);
      onGuardado();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo registrar el avance."));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <label htmlFor="av-desc" className="ui-label">
          Descripción del avance *
        </label>
        <textarea
          id="av-desc"
          required
          minLength={3}
          rows={3}
          value={descripcion}
          onChange={(e) => setDescripcion(e.target.value)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="av-fecha" className="ui-label">
          Fecha (por defecto, hoy)
        </label>
        <input
          id="av-fecha"
          type="date"
          value={fecha}
          onChange={(e) => setFecha(e.target.value)}
          className="ui-control"
        />
      </div>
      {error && (
        <FeedbackMessage tone="error" role="alert">
          {error}
        </FeedbackMessage>
      )}
      <div className="flex justify-end">
        <Button type="submit" loading={guardando}>
          Registrar avance
        </Button>
      </div>
    </form>
  );
}

/** RF-GRAD-001 / BR-004: solo la CPR crea y modifica; la coordinación consulta. */
export function TrabajosFinalesPage() {
  const { tieneRol, usuario } = useAuth();
  const esCpr = usuario?.rol === "CPR";
  const { estado, recargar } = useCarga(fetchTrabajosFinales, []);
  const [editando, setEditando] = useState<TrabajoFinal | "nuevo" | null>(null);
  const [avance, setAvance] = useState<TrabajoFinal | null>(null);
  const [entregas, setEntregas] = useState<TrabajoFinal | null>(null);

  return (
    <PageLayout width="wide">
      <PageHeader
        eyebrow="Seguimiento de graduación"
        title="Trabajos finales y tesis"
        description={
          esCpr
            ? "Registrá TFI y tesis, corregí las versiones que suben los alumnos y cargá la aprobación de la CPR."
            : "Consulta de trabajos finales. Solo la Comisión de Posgrado Regional puede modificarlos."
        }
        actions={
          esCpr && (
            <Button onClick={() => setEditando("nuevo")}>
              Registrar trabajo
            </Button>
          )
        }
      />

      {!esCpr && tieneRol("COORDINADOR") && (
        <FeedbackMessage tone="info" className="mb-5">
          Vista de solo lectura (BR-004).
        </FeedbackMessage>
      )}

      {estado.tipo === "cargando" && (
        <Cargando texto="Cargando trabajos finales..." />
      )}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" &&
        (estado.datos.length === 0 ? (
          <EmptyState title="No hay trabajos registrados">
            Todavía no se registraron TFI ni tesis.
          </EmptyState>
        ) : (
          <div
            className="ui-table-shell"
            role="region"
            aria-label="Trabajos finales"
            tabIndex={0}
          >
            <table className="ui-table">
              <thead>
                <tr>
                  <th scope="col">Estudiante</th>
                  <th scope="col">Tipo / Título</th>
                  <th scope="col">Dirección</th>
                  <th scope="col">Entregas del alumno</th>
                  <th scope="col">Último avance</th>
                  <th scope="col">Aprobación CPR</th>
                  {esCpr && <th scope="col">Acciones</th>}
                </tr>
              </thead>
              <tbody>
                {estado.datos.map((t) => (
                  <tr key={t.id}>
                    <td className="px-4 py-3">
                      <span className="font-semibold text-neutral-950">
                        {t.estudiante}
                      </span>
                      <span className="block text-xs text-neutral-500">
                        {t.numeroLegajo} · {t.carrera}
                      </span>
                    </td>
                    <td className="min-w-64 px-4 py-3 text-sm">
                      <span className="font-semibold">{t.tipo}</span> ·{" "}
                      {t.titulo}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {t.director ?? (
                        <span className="text-amber-800">Sin director</span>
                      )}
                      {t.codirector && (
                        <span className="block text-xs text-neutral-500">
                          Co: {t.codirector}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {t.ultimaEntrega ? (
                        <div className="flex flex-col items-start gap-1">
                          <BadgeEntrega estado={t.ultimaEntrega.estado} />
                          <span className="text-xs text-neutral-500">
                            Versión {t.ultimaEntrega.version} de {t.entregas}
                          </span>
                        </div>
                      ) : (
                        <span className="text-neutral-500">Sin entregas</span>
                      )}
                      {t.entregas > 0 && (
                        <Button
                          size="sm"
                          variant={
                            esCpr && t.ultimaEntrega?.estado === "EN_CORRECCION"
                              ? "primary"
                              : "ghost"
                          }
                          className="mt-2"
                          onClick={() => setEntregas(t)}
                        >
                          {esCpr && t.ultimaEntrega?.estado === "EN_CORRECCION"
                            ? "Corregir"
                            : "Ver entregas"}
                        </Button>
                      )}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {formatearFecha(t.fechaUltimoAvance)}
                      {t.descripcionUltimoAvance && (
                        <span className="block max-w-56 truncate text-xs text-neutral-500">
                          {t.descripcionUltimoAvance}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-sm whitespace-nowrap">
                      {formatearFecha(t.fechaAprobacionCpr)}
                      {t.numeroResolucion && (
                        <span className="block text-xs text-neutral-500">
                          Res. {t.numeroResolucion}
                        </span>
                      )}
                    </td>
                    {esCpr && (
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setEditando(t)}
                          >
                            Editar
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => setAvance(t)}
                          >
                            Avance
                          </Button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}

      {editando && (
        <Modal
          titulo={
            editando === "nuevo"
              ? "Registrar trabajo final"
              : "Editar trabajo final"
          }
          onClose={() => setEditando(null)}
          ancho="lg"
        >
          <FormularioTrabajo
            trabajo={editando === "nuevo" ? null : editando}
            onCancelar={() => setEditando(null)}
            onGuardado={() => {
              setEditando(null);
              recargar();
            }}
          />
        </Modal>
      )}
      {entregas && (
        <ModalEntregas
          trabajo={entregas}
          puedeCorregir={esCpr}
          onClose={() => setEntregas(null)}
          onCorregida={recargar}
        />
      )}
      {avance && (
        <Modal
          titulo={`Avance: ${avance.estudiante}`}
          onClose={() => setAvance(null)}
        >
          <FormularioAvance
            trabajo={avance}
            onGuardado={() => {
              setAvance(null);
              recargar();
            }}
          />
        </Modal>
      )}
    </PageLayout>
  );
}
