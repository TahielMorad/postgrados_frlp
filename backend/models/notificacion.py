import uuid

from sqlalchemy import Column, DateTime, String, Text

from database import Base
from utils import ahora


class Notificacion(Base):
    """Registro de emails enviados; también evita repetir recordatorios."""

    __tablename__ = "notificaciones"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tipo = Column(String(50), nullable=False, index=True)
    destinatario = Column(String(255), nullable=False)
    asunto = Column(String(255), nullable=False)
    cuerpo = Column(Text, nullable=True)
    # Clave de deduplicación (ej: "seminario-id:2026-11-21").
    referencia = Column(String(255), nullable=True, index=True)
    # ENVIADO | CONSOLA | ERROR
    estado = Column(String(20), nullable=False, default="ENVIADO")
    created_at = Column(DateTime, default=ahora)
