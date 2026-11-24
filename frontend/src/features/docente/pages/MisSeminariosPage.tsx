import { Link } from "react-router";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import { EmptyState } from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import { formatearFecha } from "../../../shared/utils/formato";
import { fetchSeminarios } from "../api/docenteApi";

/** BR-007: el docente solo ve sus propios seminarios (lo filtra el backend). */
export function MisSeminariosPage() {
  const { estado, recargar } = useCarga(fetchSeminarios, []);

  return (
    <PageLayout width="wide">
      <PageHeader
        eyebrow="Gestión docente"
        title="Mis seminarios"
        description="Elegí un seminario para registrar la asistencia y cargar las notas finales."
      />
      {estado.tipo === "cargando" && (
        <Cargando texto="Cargando seminarios..." />
      )}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" &&
        (estado.datos.length === 0 ? (
          <EmptyState title="No tenés seminarios asignados">
            Si creés que es un error, consultá con la coordinación.
          </EmptyState>
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {estado.datos.map((s) => (
              <li key={s.id} className="ui-surface flex flex-col gap-3 p-5">
                <p className="ui-eyebrow">{s.codigo ?? "Seminario"}</p>
                <h2 className="font-display text-xl font-bold text-neutral-950">
                  {s.nombre}
                </h2>
                <p className="text-sm text-neutral-600">
                  {s.carrera} · {s.cohorte}
                </p>
                <dl className="grid grid-cols-2 gap-2 text-sm">
                  <div>
                    <dt className="font-semibold text-neutral-500">
                      Estudiantes
                    </dt>
                    <dd>{s.inscriptos}</dd>
                  </div>
                  <div>
                    <dt className="font-semibold text-neutral-500">
                      Límite de actas
                    </dt>
                    <dd>{formatearFecha(s.fechaLimiteActas)}</dd>
                  </div>
                </dl>
                <Link
                  to={`/docente/seminarios/${s.id}`}
                  className="ui-button ui-button-primary ui-button-md mt-auto"
                >
                  Abrir planilla
                  <span className="sr-only"> de {s.nombre}</span>
                </Link>
              </li>
            ))}
          </ul>
        ))}
    </PageLayout>
  );
}
