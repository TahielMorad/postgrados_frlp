# Implementation Plan — Sistema de Posgrado (UTN FRLP)

Plan de implementación por tickets. Cada ticket se trabaja en su rama desde `dev`
y se mergea de vuelta a `dev`; `main` solo recibe releases taggeados.

Leyenda: `[x]` completado · `[ ]` pendiente

## Release v0.1.0 — Scaffold mínimo (27/10/2026)

### T1 — Setup del workflow + scaffold del repo · `feat/T1-scaffold-estructura`
_Commits: a78ebaf, merge 9905519_
- [x] Rama `dev` creada desde `main`
- [x] `CHANGELOG.md` con entrada `[Unreleased]` (Keep a Changelog)
- [x] Estructura `backend/` + `frontend/` + `docker-compose.yml` + `.env.example` + `README.md`
- [x] `.gitignore` para Python/uv y Node/pnpm (y bytecode versionado eliminado)
- [x] README arranca con "Cómo levantar"

### T2 — Backend mínimo (FastAPI + uv) · `feat/T2-backend-minimo`
_Commits: 9912539, merge ee7aadc_
- [x] Proyecto gestionado con `uv` (`pyproject.toml` + `uv.lock`)
- [x] `GET /health` → `{"status": "ok"}`
- [x] Endpoint de dominio: `GET /api/v1/cohortes`
- [x] Conexión a PostgreSQL configurada vía `DATABASE_URL`

### T3 — Frontend mínimo (React + Vite + pnpm) · `feat/T3-frontend-minimo`
_Commits: beb61b1, merge 394ca74_
- [x] Proyecto gestionado con `pnpm` (`pnpm-lock.yaml`)
- [x] Pantalla que consume `GET /api/v1/cohortes` con estados loading / error / vacío
- [x] Proxy de Vite: `/api/*` → backend

### T4 — Docker Compose de desarrollo · `feat/T4-docker-compose-dev`
_Commits: b5a1781, merge 7d55ce2_
- [x] Servicios `postgres` (18.6), `backend`, `frontend`
- [x] Dockerfiles simples (sin multi-stage) con uv y pnpm
- [x] `docker compose up` levanta los 3 servicios; `/health` OK; frontend muestra datos
- [x] README con instrucciones verificables en máquina limpia

### T5 — Release v0.1.0 · merge `dev` → `main` + tag `v0.1.0`
- [x] T1–T4 mergeados a `dev`, sin ramas `feat/*` huérfanas
- [x] `CHANGELOG.md`: `[Unreleased]` → `[v0.1.0] - 2026-10-27`
- [x] Merge `dev` → `main` + tag anotado `v0.1.0`

### Fixes integrados en el release
- [x] `fix/docs-workflow-stack` — docs alineadas al workflow `dev` y al stack uv/pnpm (5d11545)
- [x] `fix/backend-startup-and-api-errors` — arranque abortado si fallan migraciones, logs de init_db, `.env` fuera de Docker, errores legibles en el front (8f3c195, 7991333, fd7022f, 129f1a8)
- [x] `fix/ci-pipeline` — CI con uv, pnpm y build del compose (2cd2e40)
- [x] `fix/docs-consistency` — rutas, versiones y guía de `.env` corregidas (b1133ff)

## Pendientes de v0.1.0 (resueltos en T6)
- [x] Migración Alembic 002 con los índices faltantes de `legajos` y `usuarios`
- [x] Autorización en `POST /legajos/{id}/documentos` y sin valores hardcodeados en `routers/legajos.py`
- [x] Pydantic `model_config` en lugar de `class Config`; `datetime.utcnow` reemplazado por `utils.ahora()`
- [x] Tests (pytest / Vitest) en CI con cobertura ≥ 70 %
- [x] `@tanstack/react-query` quitado (no se usaba)

## Completar SRS-001 (análisis de brechas del 2026-11-17)

Orden de trabajo: T6 primero (archivos compartidos) y después los 4 tracks en paralelo,
cada uno sobre sus propias carpetas (ver CONTRIBUTING §8).

### T6 — Fundación de módulos · `feat/T6-fundacion-modulos`
- [x] Migración `002_esquema_completo` con todas las tablas: carreras, borradores, seminarios, inscripciones a seminarios, clases, asistencias, trabajos finales, notificaciones
- [x] `deps.py` (`get_current_user`, `require_roles`), bcrypt cost 12 explícito
- [x] Servicio de email (`console`/`smtp`) con registro en `notificaciones`
- [x] Scheduler diario (APScheduler) con registro de tareas por módulo en `jobs/`
- [x] Headers de seguridad, rate limit del formulario público, OpenAPI en `/api/docs`
- [x] Seed por módulo y contraseñas por variables de entorno
- [x] Frontend sin datos mock; rutas y menú por rol
- [x] CI: ruff, pytest con cobertura, chequeo de una sola head de Alembic, Vitest

### Track A — Core
- [x] T7 Validación completa de la inscripción, DNI/email únicos por cohorte, BR-001 y BR-009, confirmación por email
- [x] T8 Borrador del formulario guardado en el servidor y recuperable por email
- [x] T9 Documentos: autorización por token del aspirante o coordinación, vista previa, bloqueo de envío con faltantes
- [x] T10 Workflow con la tabla exacta del SRS y el rol de cada transición, número `AA-CCC-SSS`, emails, vencimiento a 30 días y graduación automática
- [x] T11 Filtros desde la API, paginación, detalle del legajo, apertura/cierre de inscripción

### Track B — MOD-B Docentes
- [x] T12 Seminarios y link único del docente (BR-007)
- [x] T13 Planilla de asistencia con autosave y porcentaje (BR-002)
- [x] T14 Calificaciones 1–10 con 1 decimal y regla de aprobación (BR-003)
- [x] T15 Recordatorios de actas a 48 hs

### Track C — MOD-C Graduación
- [x] T16 Trabajos finales y tesis, solo CPR (BR-004), registro de avances
- [x] T17 Semáforo por tipo de carrera, recálculo diario, alerta al pasar a rojo, verde solo manual (BR-008)
- [x] T18 Panel de alertas del coordinador

### Track D — MOD-D Analytics
- [x] T19 Dashboard de estadísticas
- [x] T20 Excel profesional (negrita, ancho ajustado, autofiltro, hoja de metadatos)
- [x] T21 Notificaciones automáticas (asistencia sin cargar > 2 semanas, actas < 48 hs)

### T22 — Cierre
- [x] Cobertura de la lógica de negocio ≥ 70 % (≈ 90 %)
- [x] Prueba de punta a punta del flujo completo contra PostgreSQL
- [ ] Revisión manual de UI en navegador (responsive 375–1920 px, teclado, contraste)
- [ ] Medición de NFR de rendimiento con 10.000 legajos
- [ ] Release v0.2.0 (`dev` → `main`)
