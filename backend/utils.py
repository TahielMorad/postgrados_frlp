"""Utilidades compartidas sin dependencias de dominio."""
from datetime import date, datetime, timezone


def ahora() -> datetime:
    """Fecha y hora actual en UTC, sin tzinfo (las columnas son naive UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hoy() -> date:
    return ahora().date()
