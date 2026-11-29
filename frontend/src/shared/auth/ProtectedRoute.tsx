import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import type { Rol } from "../api/types";
import { RUTA_CAMBIAR_PASSWORD, useAuth } from "./AuthContext";

interface ProtectedRouteProps {
  children: ReactNode;
  rolesPermitidos?: Rol[];
}

export function ProtectedRoute({
  children,
  rolesPermitidos,
}: ProtectedRouteProps) {
  const { usuario, tieneRol } = useAuth();
  const location = useLocation();

  if (!usuario) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // Contraseña provisoria: nada más hasta cambiarla.
  if (usuario.debeCambiarPassword) {
    return (
      <Navigate to={RUTA_CAMBIAR_PASSWORD} state={{ from: location }} replace />
    );
  }

  if (rolesPermitidos && !tieneRol(...rolesPermitidos)) {
    return (
      <div
        role="alert"
        className="mx-auto my-12 max-w-xl rounded-xl border border-red-200 bg-red-50 p-6 text-center shadow-sm"
      >
        <h2 className="text-xl font-bold text-red-900">Acceso restringido</h2>
        <p className="mt-2 text-sm text-red-800">
          Tu rol ({usuario.rol}) no tiene permisos para acceder a esta sección.
        </p>
      </div>
    );
  }

  return <>{children}</>;
}
