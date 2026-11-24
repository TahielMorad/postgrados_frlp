"""Rate limiting del formulario público (NFR-S06: máx. 10 envíos/IP/hora).

Uso en un endpoint (requiere un parámetro `request: Request`):

    @router.post("")
    @limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
    def crear(request: Request, ...): ...
"""
from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from config import settings

limiter = Limiter(key_func=get_remote_address, enabled=settings.RATE_LIMIT_ENABLED)


def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "detail": (
                "Superaste la cantidad de envíos permitidos desde tu conexión. "
                "Esperá una hora e intentá de nuevo."
            )
        },
    )
