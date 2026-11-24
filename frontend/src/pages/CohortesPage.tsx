import { useState, type FormEvent } from "react";
import {
  cambiarInscripcion,
  crearCohorte,
  fetchCohortes,
} from "../features/cohortes/api/cohortesApi";
import { ListaCohortes } from "../features/cohortes/components/ListaCohortes";
import type { Cohorte } from "../features/cohortes/types/cohorte";
import { mensajeDe } from "../shared/api/client";
import { useAuth } from "../shared/auth/AuthContext";
import { Button } from "../shared/components/Button";
import { Cargando, ErrorCarga } from "../shared/components/Cargando";
import {
  EmptyState,
  FeedbackMessage,
} from "../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";
import { useCarga } from "../shared/hooks/useCarga";

function NuevaCohorte({ onCreada }: { onCreada: () => void }) {
  const anioActual = new Date().getFullYear();
  const [anio, setAnio] = useState(anioActual + 1);
  const [nombre, setNombre] = useState(`Cohorte ${anioActual + 1}`);
  const [fechaInicio, setFechaInicio] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setGuardando(true);
    setError(null);
    try {
      await crearCohorte({
        anio,
        nombre,
        numero: 1,
        fecha_inicio: fechaInicio || null,
      });
      onCreada();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo crear la cohorte."));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form
      onSubmit={guardar}
      className="ui-surface mb-8 grid gap-4 p-5 sm:grid-cols-4 sm:items-end"
    >
      <div>
        <label htmlFor="cohorte-anio" className="ui-label">
          Año *
        </label>
        <input
          id="cohorte-anio"
          type="number"
          required
          value={anio}
          onChange={(e) => setAnio(Number(e.target.value))}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="cohorte-nombre" className="ui-label">
          Nombre *
        </label>
        <input
          id="cohorte-nombre"
          required
          minLength={3}
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
          className="ui-control"
        />
      </div>
      <div>
        <label htmlFor="cohorte-inicio" className="ui-label">
          Inicio de cursada
        </label>
        <input
          id="cohorte-inicio"
          type="date"
          value={fechaInicio}
          onChange={(e) => setFechaInicio(e.target.value)}
          className="ui-control"
        />
      </div>
      <Button type="submit" loading={guardando}>
        Crear cohorte
      </Button>
      {error && (
        <FeedbackMessage tone="error" role="alert" className="sm:col-span-4">
          {error}
        </FeedbackMessage>
      )}
    </form>
  );
}

export function CohortesPage() {
  const { tieneRol } = useAuth();
  const esCoordinacion = tieneRol("COORDINADOR");
  const { estado, recargar } = useCarga(fetchCohortes, []);
  const [procesando, setProcesando] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [creando, setCreando] = useState(false);

  async function alternar(cohorte: Cohorte) {
    setProcesando(cohorte.id);
    setError(null);
    try {
      await cambiarInscripcion(cohorte.id, !cohorte.inscripcion_abierta);
      recargar();
    } catch (err) {
      setError(mensajeDe(err, "No se pudo cambiar el período de inscripción."));
    } finally {
      setProcesando(null);
    }
  }

  return (
    <PageLayout width="wide">
      <PageHeader
        backTo="/"
        backLabel="Volver al inicio"
        eyebrow="Oferta académica"
        title="Cohortes"
        description={
          esCoordinacion
            ? "Abrí o cerrá el período de inscripción. Abrir una cohorte cierra la inscripción de las demás."
            : "Cohortes de posgrado disponibles y estado de su inscripción."
        }
        actions={
          esCoordinacion && (
            <Button variant="secondary" onClick={() => setCreando((v) => !v)}>
              {creando ? "Cancelar" : "Nueva cohorte"}
            </Button>
          )
        }
      />

      {creando && (
        <NuevaCohorte
          onCreada={() => {
            setCreando(false);
            recargar();
          }}
        />
      )}

      {error && (
        <FeedbackMessage tone="error" role="alert" className="mb-6">
          {error}
        </FeedbackMessage>
      )}

      <section aria-live="polite" aria-busy={estado.tipo === "cargando"}>
        {estado.tipo === "cargando" && (
          <Cargando texto="Cargando cohortes..." />
        )}
        {estado.tipo === "error" && (
          <ErrorCarga
            mensaje={`No se pudieron cargar las cohortes. ${estado.mensaje}`}
            onReintentar={recargar}
          />
        )}
        {estado.tipo === "ok" &&
          (estado.datos.length === 0 ? (
            <EmptyState title="No hay cohortes registradas">
              Todavía no se cargaron cohortes en el sistema.
            </EmptyState>
          ) : (
            <ListaCohortes
              cohortes={estado.datos}
              onCambiarInscripcion={esCoordinacion ? alternar : undefined}
              procesando={procesando}
            />
          ))}
      </section>
    </PageLayout>
  );
}
