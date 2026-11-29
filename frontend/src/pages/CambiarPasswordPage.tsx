import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router";
import { cambiarPasswordApi } from "../shared/api/authApi";
import { mensajeDe } from "../shared/api/client";
import { rutaInicioPorRol, useAuth } from "../shared/auth/AuthContext";
import { Button } from "../shared/components/Button";
import { FeedbackMessage } from "../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";

const LARGO_MINIMO = 8;

/** Cambio de contraseña. Obligatorio con la contraseña provisoria del alumno. */
export function CambiarPasswordPage() {
  const { usuario, actualizarUsuario } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [actual, setActual] = useState("");
  const [nueva, setNueva] = useState("");
  const [repetida, setRepetida] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  if (!usuario) return <Navigate to="/login" replace />;

  const obligatorio = Boolean(usuario.debeCambiarPassword);
  const desde = (location.state as { from?: { pathname: string } } | null)?.from
    ?.pathname;

  async function guardar(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (nueva.length < LARGO_MINIMO) {
      setError(
        `La nueva contraseña debe tener al menos ${LARGO_MINIMO} caracteres.`,
      );
      return;
    }
    if (nueva !== repetida) {
      setError("Las contraseñas nuevas no coinciden.");
      return;
    }
    setGuardando(true);
    try {
      const actualizado = await cambiarPasswordApi(actual, nueva);
      actualizarUsuario({ ...usuario!, ...actualizado });
      navigate(desde || rutaInicioPorRol(actualizado.rol), { replace: true });
    } catch (err) {
      setError(mensajeDe(err, "No se pudo cambiar la contraseña."));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <PageLayout width="narrow">
      <PageHeader
        title="Cambiar contraseña"
        description={
          obligatorio
            ? "Ingresaste con la contraseña provisoria que te enviamos por email. Elegí una contraseña propia para continuar."
            : "Elegí una nueva contraseña para tu cuenta."
        }
      />
      <form onSubmit={guardar} className="ui-form-card space-y-5" noValidate>
        <div>
          <label htmlFor="pw-actual" className="ui-label">
            {obligatorio ? "Contraseña provisoria *" : "Contraseña actual *"}
          </label>
          <input
            id="pw-actual"
            type="password"
            required
            autoComplete="current-password"
            value={actual}
            onChange={(e) => setActual(e.target.value)}
            className="ui-control"
          />
        </div>
        <div>
          <label htmlFor="pw-nueva" className="ui-label">
            Nueva contraseña *
          </label>
          <input
            id="pw-nueva"
            type="password"
            required
            minLength={LARGO_MINIMO}
            autoComplete="new-password"
            aria-describedby="pw-nueva-ayuda"
            value={nueva}
            onChange={(e) => setNueva(e.target.value)}
            className="ui-control"
          />
          <p id="pw-nueva-ayuda" className="ui-help">
            Mínimo {LARGO_MINIMO} caracteres, distinta de la anterior.
          </p>
        </div>
        <div>
          <label htmlFor="pw-repetida" className="ui-label">
            Repetí la nueva contraseña *
          </label>
          <input
            id="pw-repetida"
            type="password"
            required
            autoComplete="new-password"
            value={repetida}
            onChange={(e) => setRepetida(e.target.value)}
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
            Guardar contraseña
          </Button>
        </div>
      </form>
    </PageLayout>
  );
}
