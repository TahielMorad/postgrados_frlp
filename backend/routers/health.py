import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import get_db

router = APIRouter(tags=["Health"])
logger = logging.getLogger("health")


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Verifica el estado del servidor API y la conexión a la base de datos."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        # No se expone el detalle del error (OWASP A05).
        logger.exception("Health check: la base de datos no responde")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo conectar a la base de datos.",
        )
    return {
        "status": "ok",
        "service": "Sistema de Posgrados UTN FRLP API",
        "database": "conectada",
        "version": "1.0.0",
    }
