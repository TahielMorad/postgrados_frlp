import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { mensajeDe } from "../../../shared/api/client";
import { accesoDocentePorLinkApi } from "../../../shared/api/authApi";
import { useAuth } from "../../../shared/auth/AuthContext";
import { Button, ButtonLink } from "../../../shared/components/Button";
import { Cargando } from "../../../shared/components/Cargando";
import { FeedbackMessage } from "../../../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../../../shared/components/PageLayout";

/** RF-DOC-001: el docente entra con el link único que le pasa la coordinación. */
export function DocenteAccesoPage() {
  const { token = "" } = useParams();
  const { usuario, iniciarSesion } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  // Si ya hay otra sesión abierta (p. ej. la coordinación probando el link), entrar como
  // docente la reemplaza en todas las pestañas: se pide confirmación antes.
  const [confirmado, setConfirmado] = useState(
    () => !usuario || usuario.rol === "DOCENTE",
  );

  useEffect(() => {
    if (!confirmado) return;
    let activo = true;
    accesoDocentePorLinkApi(token)
      .then((respuesta) => {
        if (!activo) return;
        iniciarSesion(respuesta);
        navigate(
          respuesta.seminarioId
            ? `/docente/seminarios/${respuesta.seminarioId}`
            : "/docente",
          { replace: true },
        );
      })
      .catch((err) => {
        if (activo) setError(mensajeDe(err, "El link de acceso no es válido."));
      });
    return () => {
      activo = false;
    };
  }, [confirmado, token, iniciarSesion, navigate]);

  return (
    <PageLayout width="narrow">
      <PageHeader title="Acceso docente" />
      {error ? (
        <div className="space-y-4">
          <FeedbackMessage tone="error" role="alert">
            {error}
          </FeedbackMessage>
          <ButtonLink to="/login" variant="secondary">
            Ingresar con usuario y contraseña
          </ButtonLink>
        </div>
      ) : !confirmado && usuario ? (
        <div className="space-y-4">
          <FeedbackMessage tone="warning" role="alert">
            Tenés una sesión abierta como {usuario.nombre} ({usuario.rol}). Si
            entrás con este link de docente, esa sesión se cierra en todas las
            pestañas de este navegador.
          </FeedbackMessage>
          <div className="flex flex-col gap-3 sm:flex-row">
            <Button variant="primary" onClick={() => setConfirmado(true)}>
              Entrar como docente
            </Button>
            <ButtonLink to="/" variant="secondary">
              Volver sin cambiar de sesión
            </ButtonLink>
          </div>
        </div>
      ) : (
        <Cargando texto="Validando tu link de acceso..." />
      )}
    </PageLayout>
  );
}
