# Changelog — Sistema de Posgrado

Todos los cambios notables de este proyecto se documentan en este archivo.

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.0.0/).
Este proyecto sigue [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

## [1.0.0] - 2026-12-05

### Transversal
- Migración `002_esquema_completo` con el esquema de todos los módulos (y los índices que faltaban en la 001)
- Autorización por rol en el backend (`deps.require_roles`); bcrypt con cost 12 explícito
- Servicio de email (`EMAIL_BACKEND=console|smtp`) con registro de notificaciones
- Tareas diarias con APScheduler, ejecutables a mano desde Coordinación → Sistema
- Headers de seguridad (X-Content-Type-Options, X-Frame-Options, CSP) y rate limit del formulario público (10/IP/hora)
- OpenAPI en `/api/docs` (solo en desarrollo) y errores de validación en español por campo
- Suite de tests: 117 tests de backend (≈ 90 % de cobertura) y Vitest en el frontend; CI con ruff, cobertura mínima y chequeo de una sola head de Alembic
- Menú y rutas por rol; el frontend ya no simula respuestas cuando falla el backend

### Core
- Formulario de inscripción validado también en el backend: DNI y email únicos por cohorte, hasta 2 carreras, solo con inscripción abierta
- Borrador del formulario guardado en el servidor y recuperable desde cualquier dispositivo con el enlace que se envía por email (no alcanza con escribir el correo)
- Documentos: subida inmediata, vista previa, reemplazo, descarga solo para el aspirante dueño o la coordinación, envío bloqueado si faltan obligatorios
- Workflow de estados con la tabla exacta del SRS, validación del rol de cada transición, número de legajo `AA-CCC-SSS` secuencial y emails en cada paso
- Vencimiento automático de reservas a los 30 días y graduación automática
- Listado paginado con filtros desde la API, detalle del legajo con historial, y apertura/cierre de inscripción por cohorte

### MOD-B Docente
- Seminarios con link único de acceso para el docente (solo ve los suyos)
- Planilla de asistencia con guardado automático y porcentaje sobre clases dictadas
- Notas de 1 a 10 con un decimal y estado Aprobado/Desaprobado según nota y asistencia
- Recordatorio diario de actas a 48 hs del vencimiento

### Roles
- Se elimina el rol `ADMIN` (fuera del SRS): ya no hay superusuario y cada endpoint declara sus roles. La migración `003_rol_alumno` borra los usuarios `ADMIN` existentes. El router `/admin` pasa a `/sistema` (coordinación)
- Nuevo rol `ALUMNO`: la cuenta se crea al aprobar el legajo y el usuario y la contraseña provisoria se envían por email junto al número de legajo; el primer ingreso obliga a cambiarla. VENCER y DAR_BAJA desactivan la cuenta. La coordinación puede reenviar las credenciales desde el detalle del legajo

### MOD-C Graduación
- Entregas del trabajo final: el alumno sube versiones en PDF y el CPR las corrige (observada / aprobada, devolución y PDF corregido opcional). Emails al CPR por cada entrega y al alumno por cada corrección
- Emails nuevos enviados después del commit (`email_service.enviar_tras_commit`); email de prueba y configuración SMTP visibles en Coordinación → Sistema
- Registro de TFI/tesis y avances, solo por la CPR
- Semáforo por tipo de carrera recalculado a diario, alerta y estado En Riesgo al pasar a rojo, verde solo manual por la coordinación
- Panel de alertas del coordinador

### MOD-D Analytics
- Dashboard: inscriptos por cohorte, retención, desgranamiento, tiempo promedio de graduación y estudiantes en riesgo
- Excel generado en el backend con encabezados en negrita, ancho ajustado, autofiltro y hoja de metadatos
- Avisos automáticos por asistencia sin cargar hace más de 2 semanas y actas a menos de 48 hs

### Correcciones
- El Excel de reportes escapa los valores que empiezan con `=`, `+`, `-`, `@`, tabulación o retorno de carro, para que no se ejecuten como fórmulas al abrirlo
- Subida de documentos: si falla la transacción se borra el PDF guardado, y las subidas concurrentes del mismo tipo responden 409 en vez de error
- El header `Content-Disposition` queda expuesto por CORS, así las descargas conservan su nombre cuando el frontend corre en otro origen
- Los emails del workflow (envío, observación, rechazo, matrícula, graduación, vencimiento, alertas y reportes) salen después del commit
- El DNI acepta solo dígitos ASCII (`0-9`) y se guarda sin ceros a la izquierda, así la unicidad por cohorte no se esquiva
- El número de cohorte es único por año (restricción `(anio, numero)`, asignación automática y 409 si ya se usa); la migración `004` renumera los duplicados existentes
- El borrador del formulario ya no se puede leer ni pisar solo con el correo: requiere el enlace enviado por email
- Un aspirante que perdió el enlace de su preinscripción puede pedir uno nuevo con correo y documento; el anterior deja de funcionar y no se envía a legajos cerrados
- Manual de usuario con un capítulo de instalación y puesta en marcha, y la recuperación del enlace de acceso en la sección de aspirantes
- El login real nunca funcionaba con los usuarios semilla `@fenix.test` (el validador de email rechaza `.test`); el mock del frontend lo ocultaba

## [v0.1.0] - 2026-10-27

### Added
- Workflow de Git: rama de integración `dev`, ramas `feat/T{N}-*` / `fix/*` y releases taggeados en `main`
- `IMPLEMENTATION_PLAN.md` con el estado de cada ticket
- Backend mínimo: FastAPI gestionado con uv, `GET /health` (liveness) y `GET /api/v1/cohortes`
- Frontend mínimo: pantalla `/cohortes` (React + Vite + pnpm) con estados de carga, error y lista vacía, y proxy de Vite `/api/*` → backend
- Docker Compose de desarrollo con `postgres:18.6`, backend y frontend (Dockerfiles simples)
- README con la sección "Cómo levantar" verificable en máquina limpia

### Changed
- Backend movido de `src/core/` a `backend/` y de pip/`requirements.txt` a uv (`pyproject.toml` + `uv.lock`)
- Frontend migrado de npm a pnpm y del puerto 3000 al 5173
- CORS configurable con `CORS_ORIGINS`
- CI reescrito para uv, pnpm y build del compose
- CONTRIBUTING, SETUP_LOCAL y guías de entrega alineadas al workflow `dev` y al stack real

### Fixed
- El backend no arrancaba: faltaba `email-validator` y bcrypt 5 rompía passlib (se fija `bcrypt<4.1`)
- El arranque se aborta si fallan las migraciones (antes seguía al seed con el esquema roto)
- Los logs de migraciones y seed de `init_db` no se veían
- El backend fuera de Docker ignoraba el `.env`
- Mensajes de error legibles en el frontend para errores de validación (422) y backend caído (502)
- El CI corría npm sobre el backend Python y rutas inexistentes

### Removed
- Bytecode de Python (`__pycache__/*.pyc`) que estaba versionado por error
- Servicio MailHog del compose de desarrollo
