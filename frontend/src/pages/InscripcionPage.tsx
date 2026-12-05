import { Link } from "react-router";
import { InscripcionForm } from "../features/inscripcion/components/InscripcionForm";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";

export function InscripcionPage() {
  return (
    <PageLayout width="content">
      <PageHeader
        backTo="/"
        backLabel="Volver al inicio"
        title="Inscripción a posgrado"
        description="Completá tus datos personales para iniciar la inscripción."
      />

      <p className="-mt-4 mb-6 text-sm text-neutral-600">
        ¿Ya te inscribiste y perdiste el enlace?{" "}
        <Link to="/inscripcion/documentos" className="ui-text-link">
          Pedí un enlace nuevo
        </Link>
      </p>

      <InscripcionForm />
    </PageLayout>
  );
}
