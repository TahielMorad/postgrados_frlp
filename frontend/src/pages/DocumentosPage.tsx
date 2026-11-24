import { useSearchParams } from "react-router";
import { DocumentUploadForm } from "../features/documentos/components/DocumentUploadForm";
import {
  guardarInscripcionEnCurso,
  leerInscripcionEnCurso,
} from "../features/inscripcion/api/inscripcionApi";
import { ButtonLink } from "../shared/components/Button";
import { FeedbackMessage } from "../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";

export function DocumentosPage() {
  const [params] = useSearchParams();
  // El link del email trae ?legajo=&token=; si no, se usa la inscripción en curso.
  const desdeLink =
    params.get("legajo") && params.get("token")
      ? {
          id: params.get("legajo") as string,
          token: params.get("token") as string,
        }
      : null;
  if (desdeLink) guardarInscripcionEnCurso(desdeLink);
  const inscripcion = desdeLink ?? leerInscripcionEnCurso();

  return (
    <PageLayout width="content">
      <PageHeader
        backTo="/inscripcion"
        backLabel="Volver a la inscripción"
        title="Documentación de la inscripción"
        description="Adjuntá los documentos requeridos en formato PDF. Cada archivo puede tener un máximo de 5 MB."
      />

      <div className="ui-form-card">
        {inscripcion ? (
          <DocumentUploadForm
            legajoId={inscripcion.id}
            token={inscripcion.token}
          />
        ) : (
          <div className="space-y-4">
            <FeedbackMessage tone="warning">
              No encontramos una inscripción en curso en este navegador.
              Completá el formulario o abrí el enlace que te enviamos por email.
            </FeedbackMessage>
            <ButtonLink to="/inscripcion">Ir al formulario</ButtonLink>
          </div>
        )}
      </div>
    </PageLayout>
  );
}
