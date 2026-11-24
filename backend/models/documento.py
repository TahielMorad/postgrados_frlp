import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from database import Base
from utils import ahora


class Documento(Base):
    __tablename__ = "documentos"
    __table_args__ = (
        UniqueConstraint("legajo_id", "tipo", name="uq_documentos_legajo_tipo"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    # BR-006: sin borrado en cascada (los documentos se conservan >= 5 años).
    legajo_id = Column(
        String(36), ForeignKey("legajos.id", ondelete="RESTRICT"), nullable=False
    )
    tipo = Column(String(50), nullable=False)
    path_storage = Column(String(500), nullable=False)
    nombre_original = Column(String(255), nullable=True)
    checksum_sha256 = Column(String(64), nullable=True)
    tamanio_bytes = Column(Integer, nullable=True)
    fecha_subida = Column(DateTime, default=ahora)

    legajo = relationship("Legajo", back_populates="documentos")
