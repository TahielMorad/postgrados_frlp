from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from config import settings
from rate_limit import limiter, rate_limit_handler
from routers import (
    asistencia,
    auth,
    calificaciones,
    carreras,
    cohortes,
    documentos,
    entregas_tf,
    health,
    inscripciones,
    legajos,
    reportes,
    semaforo,
    seminarios,
    sistema,
    trabajos_finales,
)
from services.scheduler import iniciar_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = iniciar_scheduler()
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


# NFR-M02: OpenAPI en /api/docs solo en ambiente de desarrollo.
app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    openapi_url="/api/openapi.json" if settings.es_desarrollo else None,
    docs_url="/api/docs" if settings.es_desarrollo else None,
    redoc_url=None,
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

CSP_API = "default-src 'none'; frame-ancestors 'none'"
CSP_DOCS = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; frame-ancestors 'none'"
)


@app.middleware("http")
async def headers_de_seguridad(request: Request, call_next):
    """NFR-S05: X-Content-Type-Options, X-Frame-Options y Content-Security-Policy."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        CSP_DOCS if request.url.path.startswith("/api/docs") else CSP_API
    )
    return response


MENSAJES_VALIDACION = {
    "missing": "Este campo es obligatorio",
    "string_type": "Debe ser un texto",
    "int_parsing": "Debe ser un número entero",
    "bool_parsing": "Debe ser verdadero o falso",
    "date_from_datetime_parsing": "Ingresá una fecha válida (AAAA-MM-DD)",
    "date_parsing": "Ingresá una fecha válida (AAAA-MM-DD)",
    "value_error": None,  # usa el mensaje propio del validador
    "literal_error": "El valor elegido no es una opción válida",
    "enum": "El valor elegido no es una opción válida",
    "string_too_short": "El texto es demasiado corto",
    "string_too_long": "El texto es demasiado largo",
    "string_pattern_mismatch": "El formato no es válido",
}


@app.exception_handler(RequestValidationError)
async def errores_de_validacion(request: Request, exc: RequestValidationError):
    """NFR-U02: errores en español, con el campo a resaltar."""
    detalle = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path", "form")]
        msg = MENSAJES_VALIDACION.get(err.get("type", "")) or str(err.get("msg", ""))
        msg = msg.removeprefix("Value error, ")
        if "email" in msg.lower() and "valid" in msg.lower():
            msg = "Ingresá un correo electrónico válido"
        detalle.append({"campo": ".".join(loc), "loc": err.get("loc"), "msg": msg})
    return JSONResponse(status_code=422, content={"detail": detalle})


for modulo in (
    health,
    auth,
    inscripciones,
    legajos,
    documentos,
    cohortes,
    carreras,
    seminarios,
    asistencia,
    calificaciones,
    trabajos_finales,
    entregas_tf,
    semaforo,
    reportes,
    sistema,
):
    app.include_router(modulo.router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["Health"])
def liveness():
    """Liveness probe: no consulta la base de datos."""
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "message": "Bienvenido/a al Backend API del Sistema de Posgrados UTN FRLP",
        "docs": "/api/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
