import { useState, type ReactNode } from "react";
import { Link } from "react-router";
import { mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";
import { useCarga } from "../../../shared/hooks/useCarga";
import { formatearPorcentaje } from "../../../shared/utils/formato";
import { BadgeEstado } from "../../legajos/components/BadgeEstado";
import { BadgeSemaforo } from "../../legajos/components/BadgeSemaforo";
import type { EstadoLegajo } from "../../legajos/types/legajo";
import {
  exportarEstadisticas,
  fetchDashboard,
  type MetricaCohorte,
} from "../api/reportesApi";

function Tile({
  etiqueta,
  valor,
  detalle,
}: {
  etiqueta: string;
  valor: ReactNode;
  detalle?: string;
}) {
  return (
    <div className="ui-surface p-5">
      <p className="text-sm font-semibold text-neutral-600">{etiqueta}</p>
      <p className="mt-2 font-display text-3xl font-bold text-neutral-950 tabular-nums">
        {valor}
      </p>
      {detalle && <p className="mt-1 text-xs text-neutral-500">{detalle}</p>}
    </div>
  );
}

/** Una sola serie (inscriptos), barras horizontales finas con tooltip. */
function BarrasInscriptos({ cohortes }: { cohortes: MetricaCohorte[] }) {
  const maximo = Math.max(1, ...cohortes.map((c) => c.inscriptos));
  return (
    <ul className="space-y-3" aria-label="Inscriptos por cohorte">
      {cohortes.map((c) => (
        <li
          key={c.id}
          className="grid grid-cols-[7rem_1fr_3rem] items-center gap-3 text-sm"
        >
          <span className="truncate text-neutral-700">{c.nombre}</span>
          <span className="h-3 rounded-r bg-neutral-100" aria-hidden="true">
            <span
              title={`${c.nombre}: ${c.inscriptos} inscriptos`}
              className="block h-3 rounded-r bg-utn-600 transition-opacity hover:opacity-80"
              style={{ width: `${(c.inscriptos / maximo) * 100}%` }}
            />
          </span>
          <span className="text-right font-semibold text-neutral-900 tabular-nums">
            {c.inscriptos}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** RF-REP-001: dashboard de estadísticas para la conducción. */
export function DashboardPage() {
  const { estado, recargar } = useCarga(fetchDashboard, []);
  const [exportando, setExportando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function exportar() {
    setExportando(true);
    setError(null);
    try {
      await exportarEstadisticas();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo generar el Excel."));
    } finally {
      setExportando(false);
    }
  }

  return (
    <PageLayout width="wide">
      <PageHeader
        eyebrow="Analytics académico"
        title="Estadísticas del posgrado"
        description="Inscripción, retención, graduación y riesgo académico por cohorte."
        actions={
          <Button variant="secondary" onClick={exportar} loading={exportando}>
            Exportar Excel
          </Button>
        }
      />
      {error && (
        <FeedbackMessage tone="error" role="alert" className="mb-5">
          {error}
        </FeedbackMessage>
      )}

      {estado.tipo === "cargando" && (
        <Cargando texto="Calculando métricas..." />
      )}
      {estado.tipo === "error" && (
        <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
      )}
      {estado.tipo === "ok" &&
        (() => {
          const d = estado.datos;
          const dias = d.totales.tiempoPromedioGraduacionDias;
          return (
            <div className="space-y-8">
              <section
                aria-label="Indicadores principales"
                className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5"
              >
                <Tile
                  etiqueta="Inscriptos"
                  valor={d.totales.inscriptos}
                  detalle="Todas las cohortes"
                />
                <Tile
                  etiqueta="Estudiantes activos"
                  valor={d.totales.activos}
                />
                <Tile
                  etiqueta="Tasa de retención"
                  valor={formatearPorcentaje(d.totales.retencion)}
                  detalle="Activos + graduados sobre matriculados"
                />
                <Tile
                  etiqueta="Tiempo promedio de graduación"
                  valor={
                    dias === null ? "—" : `${(dias / 365).toFixed(1)} años`
                  }
                  detalle={dias === null ? "Sin graduados" : `${dias} días`}
                />
                <Tile
                  etiqueta="En riesgo (semáforo rojo)"
                  valor={
                    <Link to="/coordinador/alertas" className="ui-text-link">
                      {d.totales.enRiesgo}
                    </Link>
                  }
                  detalle="Ver panel de alertas"
                />
              </section>

              <div className="grid gap-6 lg:grid-cols-3">
                <section className="ui-surface p-5 lg:col-span-2">
                  <h2 className="ui-section-title">Inscriptos por cohorte</h2>
                  <div className="mt-5">
                    <BarrasInscriptos cohortes={d.cohortes} />
                  </div>
                </section>
                <section className="ui-surface p-5">
                  <h2 className="ui-section-title">
                    Semáforo de estudiantes activos
                  </h2>
                  <ul className="mt-5 space-y-3">
                    {(["ROJO", "AMARILLO", "VERDE"] as const).map((nivel) => (
                      <li
                        key={nivel}
                        className="flex items-center justify-between"
                      >
                        <BadgeSemaforo nivel={nivel} />
                        <span className="font-display text-2xl font-bold tabular-nums">
                          {d.semaforo[nivel]}
                        </span>
                      </li>
                    ))}
                  </ul>
                </section>
              </div>

              <section>
                <h2 className="ui-section-title mb-4">
                  Retención y desgranamiento por cohorte
                </h2>
                <div
                  className="ui-table-shell"
                  role="region"
                  aria-label="Métricas por cohorte"
                  tabIndex={0}
                >
                  <table className="ui-table">
                    <thead>
                      <tr>
                        <th scope="col">Cohorte</th>
                        <th scope="col">Inscriptos</th>
                        <th scope="col">Matriculados</th>
                        <th scope="col">Activos</th>
                        <th scope="col">Graduados</th>
                        <th scope="col">Bajas</th>
                        <th scope="col">Retención</th>
                        <th scope="col">Desgranamiento</th>
                      </tr>
                    </thead>
                    <tbody>
                      {d.cohortes.map((c) => (
                        <tr key={c.id} className="tabular-nums">
                          <th
                            scope="row"
                            className="px-4 py-3 text-left font-semibold"
                          >
                            {c.nombre}
                          </th>
                          <td className="px-4 py-3">{c.inscriptos}</td>
                          <td className="px-4 py-3">{c.matriculados}</td>
                          <td className="px-4 py-3">{c.activos}</td>
                          <td className="px-4 py-3">{c.graduados}</td>
                          <td className="px-4 py-3">{c.bajas}</td>
                          <td className="px-4 py-3">
                            {formatearPorcentaje(c.retencion)}
                          </td>
                          <td className="px-4 py-3">
                            {formatearPorcentaje(c.desgranamiento)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              <div className="grid gap-6 lg:grid-cols-2">
                <section className="ui-surface p-5">
                  <h2 className="ui-section-title">Legajos por estado</h2>
                  <ul className="mt-4 grid grid-cols-2 gap-3">
                    {Object.entries(d.distribucionEstados).map(([est, n]) => (
                      <li
                        key={est}
                        className="flex items-center justify-between gap-2"
                      >
                        <BadgeEstado estado={est as EstadoLegajo} />
                        <span className="font-semibold tabular-nums">{n}</span>
                      </li>
                    ))}
                  </ul>
                </section>
                <section className="ui-surface p-5">
                  <h2 className="ui-section-title">Estudiantes en riesgo</h2>
                  {d.estudiantesEnRiesgo.length === 0 ? (
                    <p className="mt-4 text-sm text-neutral-600">
                      No hay estudiantes en rojo.
                    </p>
                  ) : (
                    <ul className="mt-4 divide-y divide-neutral-200">
                      {d.estudiantesEnRiesgo.map((e) => (
                        <li key={e.id} className="py-2 text-sm">
                          <Link
                            to={`/coordinador/legajos/${e.id}`}
                            className="ui-text-link font-semibold"
                          >
                            {e.nombre}
                          </Link>
                          <span className="block text-xs text-neutral-500">
                            {e.carrera} · {e.cohorte}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              </div>
            </div>
          );
        })()}
    </PageLayout>
  );
}
