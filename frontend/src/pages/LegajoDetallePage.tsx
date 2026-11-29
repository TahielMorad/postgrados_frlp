import { useState, type ReactNode } from "react";
import { useParams } from "react-router";
import { VisorPdf } from "../features/documentos/components/VisorPdf";
import {
  fetchLegajo,
  reenviarCredencialesAlumno,
} from "../features/legajos/api/legajosApi";
import { BadgeEstado } from "../features/legajos/components/BadgeEstado";
import { BadgeSemaforo } from "../features/legajos/components/BadgeSemaforo";
import { ModalCambioEstado } from "../features/legajos/components/ModalCambioEstado";
import type {
  DocumentoLegajo,
  LegajoDetalle,
} from "../features/legajos/types/legajo";
import { Button } from "../shared/components/Button";
import { Cargando, ErrorCarga } from "../shared/components/Cargando";
import { mensajeDe } from "../shared/api/client";
import { FeedbackMessage } from "../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";
import { useCarga } from "../shared/hooks/useCarga";
import { formatearFecha, formatearFechaHora } from "../shared/utils/formato";

function Dato({
  etiqueta,
  children,
}: {
  etiqueta: string;
  children: ReactNode;
}) {
  return (
    <div>
      <dt className="text-xs font-semibold tracking-wide text-neutral-500 uppercase">
        {etiqueta}
      </dt>
      <dd className="mt-1 text-sm break-words text-neutral-900">
        {children || "—"}
      </dd>
    </div>
  );
}

function CuentaAlumno({
  legajoId,
  cuenta,
  onEnviada,
}: {
  legajoId: string;
  cuenta: NonNullable<LegajoDetalle["cuentaAlumno"]> | null;
  onEnviada: () => void;
}) {
  const [enviando, setEnviando] = useState(false);
  const [resultado, setResultado] = useState<{
    tono: "success" | "error";
    texto: string;
  } | null>(null);

  async function reenviar() {
    setEnviando(true);
    setResultado(null);
    try {
      const { mensaje } = await reenviarCredencialesAlumno(legajoId);
      setResultado({ tono: "success", texto: mensaje });
      onEnviada();
    } catch (err) {
      setResultado({
        tono: "error",
        texto: mensajeDe(err, "No se pudieron enviar las credenciales."),
      });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Seccion titulo="Cuenta de alumno">
      <dl className="grid gap-4">
        <Dato etiqueta="Usuario">{cuenta?.email ?? "Sin cuenta"}</Dato>
        {cuenta && (
          <Dato etiqueta="Estado">
            {!cuenta.activa
              ? "Desactivada"
              : cuenta.debeCambiarPassword
                ? "Con contraseña provisoria (no ingresó todavía)"
                : "Activa"}
          </Dato>
        )}
      </dl>
      <p className="ui-help mt-3">
        El usuario y la contraseña provisoria se envían por email al aprobar el
        legajo. Si el alumno los perdió, generá una nueva contraseña.
      </p>
      <Button
        size="sm"
        variant="secondary"
        className="mt-3"
        loading={enviando}
        onClick={reenviar}
      >
        {cuenta
          ? "Reenviar credenciales por email"
          : "Crear cuenta y enviar credenciales"}
      </Button>
      {resultado && (
        <FeedbackMessage
          tone={resultado.tono}
          role={resultado.tono === "error" ? "alert" : "status"}
          className="mt-3"
        >
          {resultado.texto}
        </FeedbackMessage>
      )}
    </Seccion>
  );
}

function Seccion({
  titulo,
  children,
}: {
  titulo: string;
  children: ReactNode;
}) {
  return (
    <section className="ui-surface p-5 sm:p-6">
      <h2 className="ui-section-title">{titulo}</h2>
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function LegajoDetallePage() {
  const { id = "" } = useParams();
  const { estado, recargar } = useCarga((s) => fetchLegajo(id, s), [id]);
  const [cambiando, setCambiando] = useState(false);
  const [documento, setDocumento] = useState<DocumentoLegajo | null>(null);

  if (estado.tipo !== "ok") {
    return (
      <PageLayout width="wide">
        <PageHeader
          backTo="/coordinador/legajos"
          backLabel="Volver al listado"
          title="Legajo"
        />
        {estado.tipo === "cargando" ? (
          <Cargando texto="Cargando legajo..." />
        ) : (
          <ErrorCarga mensaje={estado.mensaje} onReintentar={recargar} />
        )}
      </PageLayout>
    );
  }

  const l = estado.datos;
  const cursando = ["ACTIVO", "EN_RIESGO"].includes(l.estado);

  return (
    <PageLayout width="wide">
      <PageHeader
        backTo="/coordinador/legajos"
        backLabel="Volver al listado"
        eyebrow={
          l.numeroLegajo ? `Legajo ${l.numeroLegajo}` : "Sin número de legajo"
        }
        title={`${l.apellido}, ${l.nombre}`}
        description={`${l.carrera ?? ""}${l.carreraSecundaria ? ` · ${l.carreraSecundaria}` : ""} · ${l.cohorte ?? ""}`}
        actions={
          <div className="flex flex-wrap items-center gap-3">
            <BadgeEstado estado={l.estado} />
            {cursando && <BadgeSemaforo nivel={l.semaforo} />}
            <Button onClick={() => setCambiando(true)}>Gestionar estado</Button>
          </div>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Seccion titulo="Datos personales">
            <dl className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              <Dato etiqueta={l.tipoDocumento ?? "Documento"}>{l.dni}</Dato>
              <Dato etiqueta="Nacionalidad">{l.nacionalidad}</Dato>
              <Dato etiqueta="Email">{l.email}</Dato>
              <Dato etiqueta="Email alternativo">{l.emailAlternativo}</Dato>
              <Dato etiqueta="Teléfono móvil">{l.telefonoMovil}</Dato>
              <Dato etiqueta="Teléfono fijo">{l.telefonoFijo}</Dato>
              <Dato etiqueta="Domicilio">
                {[l.domicilio, l.ciudad, l.provincia, l.pais]
                  .filter(Boolean)
                  .join(", ")}
              </Dato>
              <Dato etiqueta="Título de grado">{l.tituloGrado}</Dato>
              <Dato etiqueta="Título de posgrado">{l.tituloPosgrado}</Dato>
              <Dato etiqueta="Beca">
                {l.tieneBeca ? `Sí (${l.tipoBeca ?? "-"})` : "No"}
              </Dato>
              <Dato etiqueta="Cómo conoció la oferta">
                {l.medioConocimiento}
              </Dato>
              <Dato etiqueta="Nº de seguimiento">{l.numeroSeguimiento}</Dato>
            </dl>
            {l.motivacion && (
              <div className="mt-5 border-t border-neutral-200 pt-4">
                <Dato etiqueta="Motivación">{l.motivacion}</Dato>
              </div>
            )}
          </Seccion>

          <Seccion titulo="Documentación">
            {l.faltantes.length > 0 && (
              <FeedbackMessage tone="warning" className="mb-4">
                Faltan: {l.faltantes.map((f) => f.nombre).join(", ")}.
              </FeedbackMessage>
            )}
            {l.documentos.length === 0 ? (
              <p className="text-sm text-neutral-600">
                Sin documentos adjuntos.
              </p>
            ) : (
              <ul className="divide-y divide-neutral-200">
                {l.documentos.map((d) => (
                  <li
                    key={d.id}
                    className="flex flex-wrap items-center justify-between gap-3 py-3"
                  >
                    <div className="min-w-0">
                      <p className="font-semibold text-neutral-900">
                        {d.nombre}
                      </p>
                      <p className="text-xs break-all text-neutral-500">
                        {d.nombreOriginal} · {formatearFechaHora(d.fechaSubida)}{" "}
                        · SHA-256 {d.checksumSha256?.slice(0, 12)}…
                      </p>
                    </div>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => setDocumento(d)}
                    >
                      Ver PDF
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </Seccion>
        </div>

        <div className="space-y-6">
          <Seccion titulo="Cursada">
            <dl className="grid gap-4">
              <Dato etiqueta="Fecha de inscripción">
                {formatearFecha(l.fechaInscripcion)}
              </Dato>
              <Dato etiqueta="Aprobado (Completado)">
                {formatearFechaHora(l.fechaCompletado)}
              </Dato>
              <Dato etiqueta="Inicio de cursada">
                {formatearFecha(l.fechaInicioCursada)}
              </Dato>
              <Dato etiqueta="Graduación">
                {formatearFecha(l.fechaGraduacion)}
              </Dato>
              {cursando && (
                <Dato etiqueta="Semáforo">
                  {l.semaforo}
                  {l.semaforoManual ? " (asignado por coordinación)" : ""}
                </Dato>
              )}
            </dl>
          </Seccion>

          {l.trabajoFinal && (
            <Seccion
              titulo={
                l.trabajoFinal.tipo === "TFI"
                  ? "Trabajo Final Integrador"
                  : "Tesis"
              }
            >
              <dl className="grid gap-4">
                <Dato etiqueta="Título">{l.trabajoFinal.titulo}</Dato>
                <Dato etiqueta="Director/a">{l.trabajoFinal.director}</Dato>
                <Dato etiqueta="Codirector/a">{l.trabajoFinal.codirector}</Dato>
                <Dato etiqueta="Aprobación CPR">
                  {formatearFecha(l.trabajoFinal.fechaAprobacionCpr)}
                  {l.trabajoFinal.numeroResolucion
                    ? ` · Res. ${l.trabajoFinal.numeroResolucion}`
                    : ""}
                </Dato>
              </dl>
            </Seccion>
          )}

          {l.puedeEnviarCredenciales && (
            <CuentaAlumno
              legajoId={l.id}
              cuenta={l.cuentaAlumno}
              onEnviada={recargar}
            />
          )}

          <Seccion titulo="Historial">
            {l.historial.length === 0 ? (
              <p className="text-sm text-neutral-600">
                Sin cambios de estado registrados.
              </p>
            ) : (
              <ol className="space-y-4">
                {[...l.historial].reverse().map((h, i) => (
                  <li
                    key={i}
                    className="border-l-2 border-utn-300 pl-3 text-sm"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <BadgeEstado estado={h.estadoNuevo} />
                      <span className="text-xs text-neutral-500">
                        {formatearFechaHora(h.fecha)}
                      </span>
                    </div>
                    {h.comentario && (
                      <p className="mt-1 text-neutral-800">“{h.comentario}”</p>
                    )}
                    <p className="mt-0.5 text-xs text-neutral-500">
                      {h.usuario}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </Seccion>
        </div>
      </div>

      {cambiando && (
        <ModalCambioEstado
          legajo={l}
          transiciones={l.transiciones}
          onClose={() => setCambiando(false)}
          onGuardado={recargar}
        />
      )}
      {documento && (
        <VisorPdf
          documentoId={documento.id}
          titulo={documento.nombre}
          onClose={() => setDocumento(null)}
        />
      )}
    </PageLayout>
  );
}
