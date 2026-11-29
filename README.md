# 🎓 Sistema de Posgrado
### Sistema de Gestión Académica · UTN FRLP · Desarrollo de Software 2026

[![Estado](https://img.shields.io/badge/estado-En%20Desarrollo-yellow)](#)
[![Cobertura objetivo](https://img.shields.io/badge/cobertura-≥70%25-green)](#)
[![Versión](https://img.shields.io/badge/versión-v0.1.0-blue)](CHANGELOG.md)

> **Proyecto integrador** de la cátedra **Desarrollo de Software** — 3° año · Turno Noche · Ingeniería en Sistemas de Información · UTN FRLP · 2026

📌 **[Guía de Entrega 2 (Frontend y Diseño Institucional)](docs/ENTREGA_2.md)**  
📌 **[Guía Completa de Entrega 3 (Integración Back y Front)](docs/ENTREGA_3.md)**

---

## 🚀 Cómo levantar

> **Requisitos:** Git · Docker 24+ · Docker Compose v2. No hace falta instalar Python ni Node: todo corre en contenedores.

```bash
git clone git@github.com:TahielMorad/postgrados_frlp.git
cd postgrados_frlp
cp .env.example .env
docker compose up
# → frontend: http://localhost:5173
# → backend:  http://localhost:8000/health
```

La primera vez tarda unos minutos (construye las imágenes). El backend corre las migraciones de Alembic y carga los datos semilla solo, al arrancar.

### Verificación

| Qué | Cómo | Resultado esperado |
|-----|------|--------------------|
| Backend vivo | `curl http://localhost:8000/health` | `{"status":"ok"}` |
| Backend + base de datos | `curl http://localhost:8000/api/v1/health` | `"database":"conectada"` |
| Endpoint de dominio | `curl http://localhost:8000/api/v1/cohortes` | Lista de cohortes (JSON) |
| Frontend | Abrir http://localhost:5173/cohortes | Pantalla con las cohortes cargadas desde el backend |
| Documentación de la API | Abrir http://localhost:8000/api/docs | Swagger UI (solo con `ENVIRONMENT=development`) |

### Usuarios de prueba (datos semilla)

| Rol | Email | Contraseña | Entra a |
|-----|-------|------------|---------|
| Coordinación | `admin@fenix.test` | `Admin1234!` | Legajos, seminarios, alertas, estadísticas |
| Docente | `docente@fenix.test` | `Docente1234!` | Mis seminarios (o el link único del seminario) |
| CPR | `cpr@fenix.test` | `Cpr1234!` | Trabajos finales y tesis: registra y corrige las entregas |
| Alumno | `alumno@fenix.test` | `Alumno1234!` | Mi trabajo final: sube versiones y ve las correcciones del CPR |

No hay un rol de superusuario: cada usuario ve solo lo de su rol.

Las cuentas de alumno se crean solas cuando la coordinación **aprueba** un legajo: el usuario (email del legajo) y una contraseña provisoria llegan por email junto al número de legajo, y en el primer ingreso hay que cambiarla.

Las contraseñas semilla se configuran con `SEED_*_PASSWORD` en `.env`. Los emails, en desarrollo, no se envían: se muestran en el log del backend y en **Coordinación → Sistema** (`EMAIL_BACKEND=console`). Para enviarlos de verdad, ver [onboarding/SETUP_LOCAL.md](onboarding/SETUP_LOCAL.md#activar-el-envío-real-de-emails).

### Qué incluye

| Módulo | Funcionalidad (SRS-001) |
|--------|-------------------------|
| **Core** | Formulario público con borrador recuperable por email, carga de PDFs con vista previa, workflow de estados validado por rol, número de legajo `AA-CCC-SSS`, vencimiento automático de reservas, búsqueda con filtros y exportación a Excel, apertura/cierre de inscripción |
| **MOD-B Docentes** | Seminarios con link único de acceso, planilla de asistencia con guardado automático, notas con regla de aprobación, recordatorios de actas |
| **MOD-C Graduación** | Registro de TFI/tesis (solo CPR), semáforo de riesgo recalculado a diario con alertas, verde asignado solo por la coordinación, graduación automática |
| **MOD-D Analytics** | Dashboard de inscripción, retención, desgranamiento, tiempo de graduación y riesgo; Excel con filtros y hoja de metadatos; notificaciones automáticas |

Las tareas diarias (vencimientos, semáforo, recordatorios) corren solas a las 02:00 (`SCHEDULER_HORA`) y se pueden ejecutar a mano desde **Coordinación → Sistema**.

### Tests

```bash
cd backend && uv run pytest --cov          # 117 tests, cobertura ≥ 70% exigida en CI
cd frontend && pnpm test                    # Vitest
```

### Servicios

| Servicio | Tecnología | Puerto host |
|----------|------------|-------------|
| `postgres` | PostgreSQL 18.6 (imagen oficial) | `5432` (`DB_PORT`) |
| `backend` | FastAPI + uv · Python 3.12 | `8000` (`BACKEND_PORT`) |
| `frontend` | React 19 + Vite + pnpm | `5173` (`FRONTEND_PORT`) |

El frontend llama a `/api/*` y el proxy de Vite lo reenvía al backend, así que no hay que configurar URLs ni CORS.

### Problemas comunes

- **`port is already allocated`**: ya tenés algo usando ese puerto (por ejemplo un Postgres local en 5432). Cambiá `DB_PORT`, `BACKEND_PORT` o `FRONTEND_PORT` en `.env` y volvé a correr `docker compose up`.
- **Empezar con la base limpia**: `docker compose down -v && docker compose up`.
- **Cambié dependencias** (`pyproject.toml` / `package.json`): `docker compose up --build`.

### Desarrollo sin Docker (opcional)

```bash
# Backend (requiere uv y un Postgres accesible según DATABASE_URL del .env)
cd backend && uv sync && uv run python init_db.py && uv run uvicorn main:app --reload

# Frontend (requiere Node 20.19+ y pnpm)
cd frontend && pnpm install && pnpm dev
```

---

## ¿Qué es este proyecto?

**Sistema Postgrados** reemplaza el proceso manual de gestión de posgrado de UTN FRLP —hoy basado en Excel, carpetas físicas y correos— por una plataforma web centralizada que digitaliza el ciclo de vida del estudiante: desde la preinscripción hasta la graduación.

**Este repositorio es el punto de entrada único** para todos los equipos del curso. Cada equipo implementa el **Módulo Core (obligatorio para todos)** más **un módulo especializado** asignado por sorteo.

---
## Equipo
**Esta seccion es un template para el equipo, debe completarse en le primer commit**

| Nombre              | Rol                          | GitHub                          | Email                          |
|---------------------|------------------------------|---------------------------------|--------------------------------|
| Tahiel Morad        | Lider                        | [@TahielMorad](https://github.com/TahielMorad) | tahielmorad@gmail.com          |
| Laura Arevalo  | Desarrollador Backend        | [@canonLa](https://github.com/canonLa)  |lauracanonarevalo@gmail.com            |
| Pérez Vilmar Matias | Diseñador / Frontend         | [@vmperez2404](https://github.com/vmperez2404)   | vmperez2404@gmail.com         |
| Joaquin Tachi | Desarrollador Backend              | [@joaquintachi](https://github.com/Axlandd) | joaquintachi@gmail.com
### Reglas básicas del equipo

- **Commits**: Usa mensajes claros y en presente (ej: "Agrega login con GitHub"). Sigue la convención [Conventional Commits](https://www.conventionalcommits.org) si es posible.
- **Branching**: `main` solo recibe releases taggeados (`vX.Y.Z`) desde `dev`. Toda rama de trabajo nace de `dev` y vuelve a `dev`: `feat/T{N}-descripcion-corta` o `fix/descripcion-corta`.
- **Pull Requests**: Siempre abre un PR para revisar el código. Mínimo 1 aprobación antes de mergear.
- **Código**: Mantén el código limpio, comenta lo complejo y respeta el estilo del proyecto (usa el `.editorconfig` si existe).
- **Issues**: Reporta bugs o ideas en la sección de Issues con la plantilla correspondiente.

**Revisa las reglas completas** CONTRIBUTING.md

### Comunicación
- **Comunicacion con docentes:** Mediante CVG o presencial en horarios de catedra
- **Principal del grupo**: Usamos **Discord/Slack/Teams** (agrega el link del canal).
- **Discusiones técnicas**: En los **Issues** y **Pull Requests** del repositorio.
- **Urgencias**: Mensaje directo por WhatsApp/Telegram/Slack.
- **Horario de pair programming**: Reuniones de trabajo virtual programadas
- **Reuniones**: [Breve weekly los miércoles a las XX hs] o según necesidad.

**Cualquier duda** → Pregunta primero en el canal de #general o abre un Issue.

**Completa luego** [`onboarding/TEAM_CHARTER.md`](onboarding/TEAM_CHARTER.md) 

---

## Documentación: Por Dónde Empezar

Lee en este orden antes de escribir código:

0. **Lee este docmento README completamente. **
1. 📋 [`docs/SRS.md`](docs/SRS.md) — Qué debe hacer el sistema (fuente de verdad de requisitos)
2. 🗺️ [`docs/BFD.md`](docs/BFD.md) — Cómo funciona el negocio hoy y cómo debe ser
3. 📦 [`docs/PRD.md`](docs/PRD.md) — Detalle funcional con criterios de aceptación (Gherkin)
4. 🏗️ [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md) — Cómo estructurar el código
5. 🗓️ [`docs/CRONOGRAMA.md`](docs/CRONOGRAMA.md) — Tu roadmap personal de las próximas 30 semanas
6. 🚀 [`onboarding/Guia_KickOff.md`](onboarding/Guia_KickOff.md) — Qué entregar en la semana 3
---

## Estructura de Módulos

| Módulo | Descripción | Estado |
|--------|-------------|--------|
| **CORE** *(todos los equipos)* | Inscripción, legajo digital, workflow de estados, gestión documental | 🟡 En kickoff |
| **MOD-B** | Gestión Docente: asistencia digital, calificaciones, recordatorios automáticos | 🔴 Pendiente |
| **MOD-C** | Seguimiento de Graduación: TFI/Tesis, semáforo de riesgo académico | 🔴 Pendiente |
| **MOD-D** | Analytics & Reporting: dashboards, estadísticas por cohorte, exportación | 🔴 Pendiente |

---

## Estructura del Repositorio

```
postgrados_frlp/
├── README.md                     ← Empezá acá
├── CONTRIBUTING.md               ← Cómo trabajar: ramas, commits, PRs
├── CHANGELOG.md                  ← Historial de cambios por versión
├── docker-compose.yml            ← Ambiente local unificado
├── .env.example                  ← Variables de entorno de referencia
│
├── docs/
│   ├── SRS.md                    ← Especificación de Requisitos (fuente de verdad)
│   ├── PRD.md                    ← Product Requirements Document
│   ├── BFD.md                    ← Business Flow Diagram
│   ├── ARQUITECTURA.md           ← Decisiones técnicas + diagramas C4
│   ├── CRONOGRAMA.md             ← Roadmap con fechas reales (abr–nov 2026)
│   ├── BACKLOG.md                ← Historias de usuario del equipo
│   ├── DEFINITION_OF_DONE.md     ← Criterios de completitud del equipo
│   ├── ASR.md                    ← Requisitos arquitectónicamente significativos
│   └── ENTREGA_2.md / ENTREGA_3.md ← Guías de entregas
│
├── onboarding/
│   ├── Guia_KickOff.md           ← Qué hacer en las primeras 3 semanas
│   ├── SETUP_LOCAL.md            ← Setup paso a paso con troubleshooting
│   └── TEAM_CHARTER.md           ← Contrato social del equipo
│
├── adr/                          ← Registro de decisiones de arquitectura
│   ├── ADR-000-template.md
│   └── ADR-001-stack.md          ← Primera decisión: elección de stack
│
├── IMPLEMENTATION_PLAN.md        ← Plan de implementación con estado por ticket
│
├── backend/                      ← API REST (FastAPI + uv + SQLAlchemy + Alembic)
├── frontend/                     ← SPA (React 19 + TypeScript + Vite + pnpm)
│
└── .github/
    └── workflows/
        └── ci.yml                ← Pipeline: lint + test + build en cada PR
```

---

## Calendario de Entregas 2026

| Hito | Semana | Fecha | Entregable obligatorio |
|------|--------|-------|------------------------|
| **Kickoff completo** | 3 | 01/05 | Repo + Team Charter + ASR + RFC-001 |
| **Sprint 0** | 5 | 15/05 | Auth + DB + `docker-compose up` funcionando |
| **Review 1** | 10 | 19/06 | Demo: inscripción de aspirante end-to-end |
| **Entrega Parcial** | 16 | 31/07 | `git tag v0.5` — Core completo y funcional |
| **Review 2** | 22 | 11/09 | Demo: módulo especializado funcional |
| **Code Freeze** | 27 | 16/10 | Rama `main` congelada, solo bugfixes |
| **Entrega Final** | 28 | 23/10 | `git tag v1.0` — Sistema completo |
| **Exposición** | 30-31 | 06–13/11 | Demo Day con stakeholders reales |

---

## Roles del Equipo (rotan cada 4 semanas)

| Rol | Responsabilidades | Entregables específicos |
|-----|-------------------|------------------------|
| **Product Owner** | Prioriza el backlog, gestiona historias, interfaz con el docente-cliente | PRD actualizado, minutas de sprint planning |
| **Tech Lead** | Decisiones de arquitectura, code reviews obligatorios, ADRs | Diagramas C4, ADRs, configuración CI/CD |
| **Dev Lead** | GitFlow, integración, calidad de código (linting), pair programming | Historial de commits limpio, documentación técnica |
| **QA/UX Lead** | Testing exploratorio, wireframes, criterios de aceptación, reporte de bugs | Casos de prueba, reporte de bugs, análisis UX |

---

## Definition of Done (DoD)

Una historia de usuario está **terminada** cuando cumple **todos** estos criterios:

- [ ] Código mergeado a `dev` (vía Pull Request con al menos 1 code review aprobado); a `main` solo llega en un release taggeado
- [ ] **Tests unitarios pasando** con ≥70% de cobertura en la lógica nueva
- [ ] **Linter sin errores** (ESLint + Prettier para JS/TS · PEP8 para Python)
- [ ] **Documentación de API actualizada** (Swagger/OpenAPI en `/api/docs`)
- [ ] **Probado en el entorno local de otro integrante** del equipo
- [ ] **`CHANGELOG.md` actualizado** con descripción del cambio

---

## Reglas No Negociables

> Estas reglas aplican a todos los equipos desde el día 1.

1. **Nunca pushees directamente a `main`**. Siempre via Pull Request.
2. **Los commits referencian el requisito**: `feat: REQ-CORE-002 valida tamaño de PDF`
3. **Si el pipeline de CI falla, es prioridad máxima** antes de continuar desarrollo.
4. **Las variables de entorno nunca van al repo** (`.env` está en `.gitignore`).
5. **Los bloqueos se comunican en ≤2 horas**: si estás trabado, avisá en el canal del equipo.

---

## Stack Tecnológico 
** Template a completar por el equipo** 

## Stack Tecnológico

| Capa              | Recomendado (Prioridad: Simplicidad + Demanda) | Alternativa (Mayor estructura / Enterprise) | Justificación |
|-------------------|------------------------------------------------|---------------------------------------------|-------------|
| **Frontend**     | **React 19 + TypeScript + Vite + TailwindCSS (pnpm)** | Next.js 15+ (App Router) | React sigue siendo la tecnología frontend **más demandada** del mercado. Vite es muy rápido y simple. TanStack Query simplifica mucho la gestión de datos. |
| **Backend**      | **FastAPI (Python 3.12+)**                    | NestJS (TypeScript)                        | FastAPI es **mucho más simple**, rápido de desarrollar, tiene documentación automática (Swagger) y excelente rendimiento. Ideal para proyectos académicos y APIs modernas. NestJS ofrece más estructura pero aumenta la complejidad. |
| **ORM / DB Layer** | **SQLAlchemy 2.0 + Alembic** (con async support) | Tortoise ORM o Prisma (si vas full TypeScript) | SQLAlchemy es el estándar más maduro y potente para Python. Alembic maneja migraciones muy bien. Para proyectos simples también puedes usar **SQLModel** (de tiangolo, creador de FastAPI) → aún más simple. |
| **Base de Datos** | **PostgreSQL 18.6 (Docker)**                  | ← igual                                    | Mejor relación rendimiento / features / ecosistema. Excelente con Docker. |
| **Testing**       | **Pytest + HTTPX** (unitarias + integración) + **Playwright** (E2E opcional) | Vitest + Supertest (si usas NestJS)       | Pytest es muy simple y potente. Enfocarte solo en **unitarias** como dijiste es una buena decisión para no complicar el proyecto. |
| **DevOps / Infra**| **Docker + Docker Compose + GitHub Actions** | ← igual                                    | Estándar actual. Muy simple de configurar con `docker-compose.yml`. |

### Por qué elegimos este stack

- **Alta empleabilidad**: React y PostgreSQL son de las tecnologías más solicitadas en 2026.
- **Simplicidad y velocidad de desarrollo**: FastAPI + SQLAlchemy permite crear APIs completas con muy poco código.
- **Moderno pero maduro**: Evitamos tecnologías demasiado experimentales.
- **Full Docker**: Todo el entorno se levanta con un solo comando (`docker compose up`).

**¿Quieres cambiar algo?**  
El stack es flexible. Si prefieres **full TypeScript** (React + NestJS + Prisma), también es una excelente opción (más demandada en algunas empresas, pero más verbose).
> El stack es sugerido. Si el equipo quiere otra tecnología, debe presentar un **RFC aprobado antes de la semana 4**.


---

## Canales de Ayuda

| Canal | Para qué usarlo |
|-------|----------------|
| Correo `#postgrado-general` | Dudas generales, anuncios del docente |
| Correo `#[nombre-equipo]` | Comunicación interna del equipo |
| Github Discussion `#[nombre-equipo]` | Comunicación interna del equipo |
| **Issues de GitHub** | Bugs, tareas técnicas, dudas de implementación |
| **Clínica de Código** (martes semanas 20hs, aula) | Traé código roto o decisiones difíciles |


---

*Proyecto académico · Cátedra Desarrollo de Software · UTN FRLP · 2026*
