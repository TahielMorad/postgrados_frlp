import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router";
import { mensajeDe } from "../shared/api/client";
import { rutaInicioPorRol, useAuth } from "../shared/auth/AuthContext";
import { Button } from "../shared/components/Button";
import { FeedbackMessage } from "../shared/components/FeedbackMessage";
import { PageHeader, PageLayout } from "../shared/components/PageLayout";

// Solo en desarrollo: usuarios semilla del backend (services/seed/core.py).
const credencialesDemo = import.meta.env.DEV
  ? [
      {
        rol: "Coordinación",
        email: "admin@fenix.test",
        password: "Admin1234!",
      },
      { rol: "Docente", email: "docente@fenix.test", password: "Docente1234!" },
      { rol: "CPR", email: "cpr@fenix.test", password: "Cpr1234!" },
      {
        rol: "Administración",
        email: "admin@prueba.com",
        password: "admin123",
      },
    ]
  : [];

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, usuario } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(false);

  const desde = (location.state as { from?: { pathname: string } } | null)?.from
    ?.pathname;

  if (usuario) {
    return <Navigate to={desde || rutaInicioPorRol(usuario.rol)} replace />;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Ingresá tu correo y tu contraseña.");
      return;
    }
    setCargando(true);
    try {
      const u = await login(email, password);
      navigate(desde || rutaInicioPorRol(u.rol), { replace: true });
    } catch (err) {
      setError(mensajeDe(err, "Error inesperado al iniciar sesión."));
    } finally {
      setCargando(false);
    }
  }

  return (
    <PageLayout width="content">
      <PageHeader
        backTo="/"
        backLabel="Volver al inicio"
        title="Acceso al sistema"
        description="Ingresá con tus credenciales institucionales para acceder a la gestión de posgrados."
      />

      <div className="ui-form-card">
        <form onSubmit={handleSubmit} className="space-y-6" noValidate>
          <div>
            <label htmlFor="email" className="ui-label">
              Correo electrónico *
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              aria-invalid={Boolean(error)}
              className="ui-control"
            />
          </div>

          <div>
            <label htmlFor="password" className="ui-label">
              Contraseña *
            </label>
            <input
              id="password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              aria-invalid={Boolean(error)}
              className="ui-control"
            />
          </div>

          {error && (
            <FeedbackMessage role="alert" tone="error">
              {error}
            </FeedbackMessage>
          )}

          <div className="pt-2">
            <Button type="submit" loading={cargando} className="w-full">
              Iniciar sesión
            </Button>
          </div>
        </form>

        {credencialesDemo.length > 0 && (
          <div className="mt-8 border-t border-neutral-200 pt-6">
            <h2 className="text-xs font-bold tracking-wider text-neutral-600 uppercase">
              Credenciales de prueba (solo en desarrollo)
            </h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {credencialesDemo.map((c) => (
                <button
                  key={c.email}
                  type="button"
                  onClick={() => {
                    setEmail(c.email);
                    setPassword(c.password);
                    setError(null);
                  }}
                  className="flex flex-col items-start rounded-lg border border-neutral-200 bg-neutral-50 p-3 text-left transition-colors hover:border-utn-400 hover:bg-utn-50 focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-utn-300"
                >
                  <span className="text-sm font-bold text-neutral-900">
                    {c.rol}
                  </span>
                  <span className="text-xs text-neutral-600">{c.email}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </PageLayout>
  );
}
