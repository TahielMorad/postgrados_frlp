import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { mensajeDe } from "../../../shared/api/client";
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
import { fetchCohortes } from "../../cohortes/api/cohortesApi";
import { fetchCarreras } from "../../legajos/api/legajosApi";
import {
  actualizarSeminario,
  crearSeminario,
  fetchDocentes,
  fetchSeminarios,
  regenerarLink,
} from "../api/docenteApi";
import type { Seminario, SeminarioForm } from "../types/docente";

const vacio: SeminarioForm = {
  nombre: "",
  codigo: null,
  horasCatedra: null,
  carreraId: "",
  cohorteId: "",
  docenteId: null,
  obligatorio: true,
  fechaInicio: null,
  fechaFin: null,
  fechaLimiteActas: null,
};

function desdeSeminario(s: Seminario): SeminarioForm {
  return {
    nombre: s.nombre,
    codigo: s.codigo,
    horasCatedra: s.horasCatedra,
    carreraId: s.carreraId,
    cohorteId: s.cohorteId,
    docenteId: s.docente?.id ?? null,
    obligatorio: s.obligatorio,
    fechaInicio: s.fechaInicio,
    fechaFin: s.fechaFin,
    fechaLimiteActas: s.fechaLimiteActas,
  };
}

function FormularioSeminario({
  inicial,
  seminarioId,
  onGuardado,
  onCancelar,
}: {
  inicial: SeminarioForm;
  seminarioId?: string;
  onGuardado: () => void;
  onCancelar: () => void;
}) {
  const [form, setForm] = useState(inicial);
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);
  const catalogos = useCarga(async (signal) => {
    const [carreras, cohortes, docentes] = await Promise.all([
      fetchCarreras(signal),
      fetchCohortes(signal),
      fetchDocentes(signal),
    ]);
    return { carreras, cohortes, docentes };
  }, []);

  function campo<K extends keyof SeminarioForm>(k: K, v: SeminarioForm[K]) {
    setForm((f) => ({ ...f, [k]: v }));
  }

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setGuardando(true);
    setError(null);
    try {
      if (seminarioId) await actualizarSeminario(seminarioId, form);
      else await crearSeminario(form);
      onGuardado();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo guardar el seminario."));
    } finally {
      setGuardando(false);
    }
  }

  if (catalogos.estado.tipo === "cargando") return <Cargando />;
  if (catalogos.estado.tipo === "error") {
    return (
      <ErrorCarga
        mensaje={catalogos.estado.mensaje}
        onReintentar={catalogos.recargar}
      />
    );
  }
  const { carreras, cohortes, docentes } = catalogos.estado.datos;

  return (
    <form onSubmit={guardar} className="grid gap-4 sm:grid-cols-2">
      <div className="sm:col-span-2">
        <label htmlFor="sem-nombre" className="ui-label">
          Nombre *
        </label>
        <input
          id="sem-nombre"
          required
          minLength={3}
          value={form.nombre}
          onChange={(e) => campo("nombre", e.target.value)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="sem-codigo" className="ui-label">
          Código
        </label>
        <input
          id="sem-codigo"
          value={form.codigo ?? ""}
          onChange={(e) => campo("codigo", e.target.value || null)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="sem-horas" className="ui-label">
          Horas cátedra
        </label>
        <input
          id="sem-horas"
          type="number"
          min={1}
          value={form.horasCatedra ?? ""}
          onChange={(e) =>
            campo(
              "horasCatedra",
              e.target.value ? Number(e.target.value) : null,
            )
          }
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="sem-carrera" className="ui-label">
          Carrera *
        </label>
        <select
          id="sem-carrera"
          required
          value={form.carreraId}
          onChange={(e) => campo("carreraId", e.target.value)}
          className="ui-control"
        >
          <option value="">Seleccioná una carrera</option>
          {carreras.map((c) => (
            <option key={c.id} value={c.id}>
              {c.nombre}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor="sem-cohorte" className="ui-label">
          Cohorte *
        </label>
        <select
          id="sem-cohorte"
          required
          value={form.cohorteId}
          onChange={(e) => campo("cohorteId", e.target.value)}
          className="ui-control"
        >
          <option value="">Seleccioná una cohorte</option>
          {cohortes.map((c) => (
            <option key={c.id} value={c.id}>
              {c.nombre}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor="sem-docente" className="ui-label">
          Docente
        </label>
        <select
          id="sem-docente"
          value={form.docenteId ?? ""}
          onChange={(e) => campo("docenteId", e.target.value || null)}
          className="ui-control"
        >
          <option value="">Sin asignar</option>
          {docentes.map((d) => (
            <option key={d.id} value={d.id}>
              {d.nombre} ({d.email})
            </option>
          ))}
        </select>
      </div>
      <label className="flex items-center gap-3 self-end pb-3">
        <input
          type="checkbox"
          className="ui-checkbox"
          checked={form.obligatorio}
          onChange={(e) => campo("obligatorio", e.target.checked)}
        />
        <span className="font-semibold text-neutral-800">
          Obligatorio para graduarse
        </span>
      </label>
      <div>
        <label htmlFor="sem-inicio" className="ui-label">
          Inicio
        </label>
        <input
          id="sem-inicio"
          type="date"
          value={form.fechaInicio ?? ""}
          onChange={(e) => campo("fechaInicio", e.target.value || null)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="sem-fin" className="ui-label">
          Fin
        </label>
        <input
          id="sem-fin"
          type="date"
          value={form.fechaFin ?? ""}
          onChange={(e) => campo("fechaFin", e.target.value || null)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="sem-actas" className="ui-label">
          Fecha límite de actas
        </label>
        <input
          id="sem-actas"
          type="date"
          value={form.fechaLimiteActas ?? ""}
          onChange={(e) => campo("fechaLimiteActas", e.target.value || null)}
          className="ui-control"
        />
        <p className="ui-help">
          Se envían recordatorios al docente 48 hs antes.
        </p>
      </div>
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

export function SeminariosCoordinadorPage() {
  const { estado, recargar } = useCarga(fetchSeminarios, []);
  const [editando, setEditando] = useState<Seminario | "nuevo" | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  async function copiarLink(s: Seminario) {
    if (!s.linkAcceso) return;
    try {
      await navigator.clipboard.writeText(s.linkAcceso);
      setAviso(`Link de "${s.nombre}" copiado al portapapeles.`);
    } catch {
      window.prompt("Copiá el link de acceso del docente:", s.linkAcceso);
    }
  }

  async function regenerar(s: Seminario) {
    if (!window.confirm("El link anterior dejará de funcionar. ¿Continuar?"))
      return;
    try {
      await regenerarLink(s.id);
      setAviso(`Se generó un nuevo link para "${s.nombre}".`);
      recargar();
    } catch (err) {
      setAviso(mensajeDe(err, "No se pudo regenerar el link."));
    }
  }

  return (
    <PageLayout width="wide">
      <PageHeader
        eyebrow="Gestión docente"
        title="Seminarios"
        description="Creá seminarios, asigná docentes y compartí el link único de acceso a su planilla."
        actions={
          <Button onClick={() => setEditando("nuevo")}>Nuevo seminario</Button>
        }
      />

      {aviso && (
        <FeedbackMessage tone="success" role="status" className="mb-5">
          {aviso}
        </FeedbackMessage>
      )}

      {estado.tipo === "cargando" && (
        <Cargando texto="Cargando seminarios..." />
      )}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" &&
        (estado.datos.length === 0 ? (
          <EmptyState title="No hay seminarios">
            Creá el primero con “Nuevo seminario”.
          </EmptyState>
        ) : (
          <div
            className="ui-table-shell"
            role="region"
            aria-label="Seminarios"
            tabIndex={0}
          >
            <table className="ui-table">
              <thead>
                <tr>
                  <th scope="col">Seminario</th>
                  <th scope="col">Carrera / Cohorte</th>
                  <th scope="col">Docente</th>
                  <th scope="col">Estudiantes</th>
                  <th scope="col">Período</th>
                  <th scope="col">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {estado.datos.map((s) => (
                  <tr key={s.id}>
                    <td className="px-4 py-3">
                      <span className="font-semibold text-neutral-950">
                        {s.nombre}
                      </span>
                      <span className="block text-xs text-neutral-500">
                        {s.codigo}{" "}
                        {s.obligatorio ? "· Obligatorio" : "· Optativo"}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {s.carrera}
                      <br />
                      {s.cohorte}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {s.docente?.nombre ?? "Sin asignar"}
                    </td>
                    <td className="px-4 py-3">{s.inscriptos}</td>
                    <td className="px-4 py-3 text-sm whitespace-nowrap">
                      {formatearFecha(s.fechaInicio)} –{" "}
                      {formatearFecha(s.fechaFin)}
                      <span className="block text-xs text-neutral-500">
                        Actas: {formatearFecha(s.fechaLimiteActas)}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-2">
                        <Link
                          to={`/docente/seminarios/${s.id}`}
                          className="ui-button ui-button-secondary ui-button-sm"
                        >
                          Planilla
                        </Link>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => copiarLink(s)}
                          disabled={!s.docente}
                        >
                          Copiar link
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => setEditando(s)}
                        >
                          Editar
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => regenerar(s)}
                        >
                          Regenerar link
                        </Button>
                      </div>
                    </td>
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
              ? "Nuevo seminario"
              : `Editar ${editando.nombre}`
          }
          onClose={() => setEditando(null)}
          ancho="lg"
        >
          <FormularioSeminario
            inicial={editando === "nuevo" ? vacio : desdeSeminario(editando)}
            seminarioId={editando === "nuevo" ? undefined : editando.id}
            onCancelar={() => setEditando(null)}
            onGuardado={() => {
              setEditando(null);
              setAviso("Seminario guardado.");
              recargar();
            }}
          />
        </Modal>
      )}
    </PageLayout>
  );
}
