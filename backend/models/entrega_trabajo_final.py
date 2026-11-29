import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from database import Base
from models.enums import EstadoEntrega
from utils import ahora


class EntregaTrabajoFinal(Base):
    """Versión del trabajo final subida por el alumno y su corrección del CPR.

    BR-006: los PDFs se conservan; no hay borrado en cascada.
    """

    __tablename__ = "entregas_trabajo_final"
    __table_args__ = (
        UniqueConstraint("trabajo_final_id", "version", name="uq_entregas_tf_version"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    trabajo_final_id = Column(
        String(36), ForeignKey("trabajos_finales.id"), nullable=False, index=True
    )
    version = Column(Integer, nullable=False)

    # Archivo del alumno
    path_storage = Column(String(500), nullable=False)
    nombre_original = Column(String(255), nullable=True)
    checksum_sha256 = Column(String(64), nullable=False)
    tamanio_bytes = Column(Integer, nullable=True)
    comentario_alumno = Column(String(1000), nullable=True)
    fecha_subida = Column(DateTime, default=ahora, nullable=False)

    # Corrección del CPR
    estado = Column(String(20), nullable=False, default=EstadoEntrega.EN_CORRECCION.value)
    devolucion_cpr = Column(Text, nullable=True)
    corregido_por = Column(String(255), nullable=True)
    fecha_correccion = Column(DateTime, nullable=True)
    path_correccion = Column(String(500), nullable=True)
    nombre_correccion = Column(String(255), nullable=True)
    checksum_correccion = Column(String(64), nullable=True)

    trabajo_final = relationship("TrabajoFinal", back_populates="entregas")
