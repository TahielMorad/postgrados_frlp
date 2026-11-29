from models.asistencia import Asistencia
from models.auditoria import AuditoriaLegajo
from models.borrador import BorradorInscripcion
from models.carrera import Carrera
from models.clase import Clase
from models.cohorte import Cohorte
from models.documento import Documento
from models.entrega_trabajo_final import EntregaTrabajoFinal
from models.inscripcion_seminario import InscripcionSeminario
from models.legajo import Legajo
from models.notificacion import Notificacion
from models.seminario import Seminario
from models.trabajo_final import TrabajoFinal
from models.usuario import Usuario

__all__ = [
    "Carrera",
    "Cohorte",
    "Usuario",
    "Legajo",
    "Documento",
    "AuditoriaLegajo",
    "BorradorInscripcion",
    "Seminario",
    "InscripcionSeminario",
    "Clase",
    "Asistencia",
    "TrabajoFinal",
    "EntregaTrabajoFinal",
    "Notificacion",
]
