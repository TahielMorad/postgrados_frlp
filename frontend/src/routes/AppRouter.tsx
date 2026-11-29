import type { ReactNode } from "react";
import { Route, Routes } from "react-router";
import { MiTrabajoFinalPage } from "../features/alumno/pages/MiTrabajoFinalPage";
import { AyudaPage } from "../features/ayuda/pages/AyudaPage";
import { DocenteAccesoPage } from "../features/docente/pages/DocenteAccesoPage";
import { MisSeminariosPage } from "../features/docente/pages/MisSeminariosPage";
import { PlanillaPage } from "../features/docente/pages/PlanillaPage";
import { SeminariosCoordinadorPage } from "../features/docente/pages/SeminariosCoordinadorPage";
import { AlertasSemaforoPage } from "../features/graduacion/pages/AlertasSemaforoPage";
import { TrabajosFinalesPage } from "../features/graduacion/pages/TrabajosFinalesPage";
import { DashboardPage } from "../features/reportes/pages/DashboardPage";
import { SistemaPage } from "../features/reportes/pages/SistemaPage";
import { CambiarPasswordPage } from "../pages/CambiarPasswordPage";
import { CohortesPage } from "../pages/CohortesPage";
import { DocumentosPage } from "../pages/DocumentosPage";
import { HomePage } from "../pages/HomePage";
import { InscripcionPage } from "../pages/InscripcionPage";
import { LegajoDetallePage } from "../pages/LegajoDetallePage";
import { LegajosPage } from "../pages/LegajosPage";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import type { Rol } from "../shared/api/types";
import { ProtectedRoute } from "../shared/auth/ProtectedRoute";

function Protegida({ roles, children }: { roles: Rol[]; children: ReactNode }) {
  return <ProtectedRoute rolesPermitidos={roles}>{children}</ProtectedRoute>;
}

const COORD: Rol[] = ["COORDINADOR"];

export function AppRouter() {
  return (
    <Routes>
      {/* Público */}
      <Route path="/" element={<HomePage />} />
      <Route path="/cohortes" element={<CohortesPage />} />
      <Route path="/inscripcion" element={<InscripcionPage />} />
      <Route path="/inscripcion/documentos" element={<DocumentosPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/ayuda" element={<AyudaPage />} />
      <Route path="/docente/:token" element={<DocenteAccesoPage />} />
      {/* Cualquier usuario logueado (obligatorio con contraseña provisoria). */}
      <Route path="/cambiar-password" element={<CambiarPasswordPage />} />

      {/* Core: coordinación */}
      <Route
        path="/coordinador/legajos"
        element={
          <Protegida roles={COORD}>
            <LegajosPage />
          </Protegida>
        }
      />
      <Route
        path="/coordinador/legajos/:id"
        element={
          <Protegida roles={COORD}>
            <LegajoDetallePage />
          </Protegida>
        }
      />

      {/* MOD-B: docentes */}
      <Route
        path="/docente"
        element={
          <Protegida roles={["DOCENTE"]}>
            <MisSeminariosPage />
          </Protegida>
        }
      />
      <Route
        path="/docente/seminarios/:id"
        element={
          <Protegida roles={["DOCENTE", "COORDINADOR"]}>
            <PlanillaPage />
          </Protegida>
        }
      />
      <Route
        path="/coordinador/seminarios"
        element={
          <Protegida roles={COORD}>
            <SeminariosCoordinadorPage />
          </Protegida>
        }
      />

      {/* MOD-C: graduación */}
      <Route
        path="/cpr/trabajos-finales"
        element={
          <Protegida roles={["CPR", "COORDINADOR"]}>
            <TrabajosFinalesPage />
          </Protegida>
        }
      />
      <Route
        path="/coordinador/alertas"
        element={
          <Protegida roles={COORD}>
            <AlertasSemaforoPage />
          </Protegida>
        }
      />

      {/* MOD-C: alumno (entregas del trabajo final) */}
      <Route
        path="/alumno/trabajo-final"
        element={
          <Protegida roles={["ALUMNO"]}>
            <MiTrabajoFinalPage />
          </Protegida>
        }
      />

      {/* MOD-D: analytics */}
      <Route
        path="/coordinador/dashboard"
        element={
          <Protegida roles={COORD}>
            <DashboardPage />
          </Protegida>
        }
      />
      <Route
        path="/coordinador/sistema"
        element={
          <Protegida roles={COORD}>
            <SistemaPage />
          </Protegida>
        }
      />

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
