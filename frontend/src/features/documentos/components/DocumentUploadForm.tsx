import { useState } from "react";
import { Link } from "react-router";
import { ApiError, mensajeDe } from "../../../shared/api/client";
import { Button } from "../../../shared/components/Button";
import { Cargando, ErrorCarga } from "../../../shared/components/Cargando";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { useCarga } from "../../../shared/hooks/useCarga";
import { BadgeEstado } from "../../legajos/components/BadgeEstado";
import type {
  DocumentoFaltante,
  DocumentoLegajo,
} from "../../legajos/types/legajo";
import {
  enviarARevision,
  fetchSeguimiento,
  subirDocumento,
  type SeguimientoAspirante,
} from "../api/documentosApi";
import {
  documentoFormularioBeca,
  documentosObligatorios,
  documentoTituloPosgrado,
} from "../data/documentosRequeridos";
import type { DocumentoId, DocumentoRequerido } from "../types/documento";
import { validarArchivoPdf } from "../utils/validarArchivo";
import { DocumentUploadField } from "./DocumentUploadField";
import { VisorPdf } from "./VisorPdf";

const catalogo: Record<string, DocumentoRequerido> = Object.fromEntries(
  [
    ...documentosObligatorios,
    documentoTituloPosgrado,
    documentoFormularioBeca,
  ].map((d) => [d.id, d]),
);

function mensajeFaltante(documento: DocumentoRequerido): string {
  return `Documento obligatorio faltante. ${documento.descripcion}`;
}

interface DocumentUploadFormProps {
  legajoId: string;
  token: string;
}

export function DocumentUploadForm({
  legajoId,
  token,
}: DocumentUploadFormProps) {
  const { estado, recargar, setEstado } = useCarga(
    (signal) => fetchSeguimiento(legajoId, token, signal),
    [legajoId, token],
  );
  const [errores, setErrores] = useState<Partial<Record<DocumentoId, string>>>(
    {},
  );
  const [subiendo, setSubiendo] = useState<
    Partial<Record<DocumentoId, boolean>>
  >({});
  const [enviando, setEnviando] = useState(false);
  const [errorEnvio, setErrorEnvio] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [visor, setVisor] = useState<DocumentoLegajo | null>(null);

  if (estado.tipo === "cargando")
    return <Cargando texto="Cargando tu inscripción..." />;
  if (estado.tipo === "error") {
    return (
      <ErrorCarga
        mensaje={`${estado.mensaje} Si el problema sigue, usá el enlace que te enviamos por email.`}
        onReintentar={recargar}
      />
    );
  }

  const datos = estado.datos;
  const documentos = datos.documentosRequeridos
    .map((id) => catalogo[id])
    .filter(Boolean);
  const subidos = new Map(datos.documentos.map((d) => [d.tipo, d]));
  const faltantes = documentos.filter((d) => !subidos.has(d.id));

  function actualizar(
    cambio: (d: SeguimientoAspirante) => SeguimientoAspirante,
  ) {
    setEstado((actual) =>
      actual.tipo === "ok"
        ? { tipo: "ok", datos: cambio(actual.datos) }
        : actual,
    );
  }

  async function seleccionarArchivo(documentoId: DocumentoId, archivo: File) {
    setExito(null);
    // RF-CORE-002: se rechaza ANTES de transferir si no es PDF o supera 5MB.
    const error = validarArchivoPdf(archivo);
    if (error) {
      setErrores((e) => ({ ...e, [documentoId]: error }));
      return;
    }
    setErrores((e) => ({ ...e, [documentoId]: undefined }));
    setSubiendo((s) => ({ ...s, [documentoId]: true }));
    try {
      const doc = await subirDocumento(legajoId, documentoId, archivo, token);
      actualizar((d) => ({
        ...d,
        documentos: [...d.documentos.filter((x) => x.tipo !== doc.tipo), doc],
      }));
    } catch (err) {
      setErrores((e) => ({
        ...e,
        [documentoId]: mensajeDe(
          err,
          "No se pudo subir el archivo. Intentá de nuevo.",
        ),
      }));
    } finally {
      setSubiendo((s) => ({ ...s, [documentoId]: false }));
    }
  }

  function marcarFaltantes(lista: { id: string }[]) {
    setErrores((actuales) => {
      const nuevos = { ...actuales };
      lista.forEach(({ id }) => {
        const doc = catalogo[id];
        if (doc) nuevos[doc.id] = mensajeFaltante(doc);
      });
      return nuevos;
    });
  }

  async function enviar() {
    setErrorEnvio(null);
    if (faltantes.length > 0) {
      marcarFaltantes(faltantes);
      setErrorEnvio(`Faltan ${faltantes.length} documentos obligatorios.`);
      return;
    }
    setEnviando(true);
    try {
      const res = await enviarARevision(
        legajoId,
        token,
        datos.estado === "OBSERVADO",
      );
      setExito(res.mensaje);
      recargar();
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) {
        const detalle = (
          err.data as { detail?: { faltantes?: DocumentoFaltante[] } }
        )?.detail?.faltantes;
        if (detalle) marcarFaltantes(detalle.map((f) => ({ id: f.tipo })));
      }
      setErrorEnvio(mensajeDe(err, "No se pudo enviar la preinscripción."));
    } finally {
      setEnviando(false);
    }
  }

  const visorPdf = visor && (
    <VisorPdf
      documentoId={visor.id}
      titulo={visor.nombre}
      legajoToken={token}
      onClose={() => setVisor(null)}
    />
  );

  if (!datos.editable) {
    return (
      <section className="space-y-6">
        {exito && (
          <FeedbackMessage role="status" tone="success">
            {exito}
          </FeedbackMessage>
        )}
        <div className="ui-surface space-y-3 p-5">
          <p className="text-sm text-neutral-600">
            Estado de tu preinscripción
          </p>
          <BadgeEstado estado={datos.estado} />
          <p className="text-lg font-semibold text-neutral-950">
            Número de seguimiento: {datos.numeroSeguimiento}
          </p>
          {datos.numeroLegajo && (
            <p className="text-neutral-800">
              Número de legajo: {datos.numeroLegajo}
            </p>
          )}
          <p className="text-sm text-neutral-600">
            Te vamos a avisar por email cada vez que cambie el estado.
          </p>
        </div>
        <ul className="space-y-3">
          {datos.documentos.map((d) => (
            <li
              key={d.id}
              className="flex items-center justify-between gap-3 rounded-lg border border-neutral-200 bg-white p-3"
            >
              <span className="text-sm font-semibold">{d.nombre}</span>
              <Button size="sm" variant="secondary" onClick={() => setVisor(d)}>
                Ver PDF
              </Button>
            </li>
          ))}
        </ul>
        {visorPdf}
      </section>
    );
  }

  return (
    <section className="space-y-6">
      <FeedbackMessage tone="info">
        Hola {datos.nombre}. Tu número de seguimiento es{" "}
        <strong>{datos.numeroSeguimiento}</strong>. Cada archivo se guarda al
        seleccionarlo; cuando estén todos, enviá la preinscripción a revisión.
      </FeedbackMessage>

      {datos.estado === "OBSERVADO" && datos.observacion && (
        <FeedbackMessage tone="warning" role="status">
          <p className="font-semibold">La coordinación dejó una observación:</p>
          <p>“{datos.observacion}”</p>
        </FeedbackMessage>
      )}

      <div className="space-y-4">
        {documentos.map((documento) => (
          <DocumentUploadField
            key={documento.id}
            documento={documento}
            subido={subidos.get(documento.id)}
            subiendo={Boolean(subiendo[documento.id])}
            error={errores[documento.id]}
            onSeleccionar={seleccionarArchivo}
            onVerPdf={setVisor}
          />
        ))}
      </div>

      {faltantes.length > 0 && (
        <FeedbackMessage tone={errorEnvio ? "error" : "warning"}>
          <p className="font-semibold">
            Faltan {faltantes.length} documentos obligatorios.
          </p>
          <ul className="mt-2 list-inside list-disc">
            {faltantes.map((documento) => (
              <li key={documento.id}>{documento.nombre}</li>
            ))}
          </ul>
        </FeedbackMessage>
      )}

      {errorEnvio && faltantes.length === 0 && (
        <FeedbackMessage role="alert" tone="error">
          {errorEnvio}
        </FeedbackMessage>
      )}
      {errorEnvio && faltantes.length > 0 && (
        <p role="alert" className="sr-only">
          {errorEnvio}
        </p>
      )}

      <div className="flex flex-col-reverse gap-3 border-t border-neutral-200 pt-6 sm:flex-row sm:justify-between">
        <Link to="/inscripcion" className="ui-text-link self-center text-sm">
          Volver al formulario
        </Link>
        <Button type="button" loading={enviando} onClick={enviar}>
          {datos.estado === "OBSERVADO"
            ? "Reenviar corrección"
            : "Enviar a revisión"}
        </Button>
      </div>
      {visorPdf}
    </section>
  );
}
