"""Valores de dominio compartidos (se guardan como texto en la BD)."""
from enum import Enum


class Rol(str, Enum):
    COORDINADOR = "COORDINADOR"
    DOCENTE = "DOCENTE"
    CPR = "CPR"
    ALUMNO = "ALUMNO"


class EstadoLegajo(str, Enum):
    BORRADOR = "BORRADOR"
    PENDIENTE = "PENDIENTE"
    EN_REVISION = "EN_REVISION"
    OBSERVADO = "OBSERVADO"
    COMPLETADO = "COMPLETADO"
    RECHAZADO = "RECHAZADO"
    ACTIVO = "ACTIVO"
    VENCIDO = "VENCIDO"
    GRADUADO = "GRADUADO"
    EN_RIESGO = "EN_RIESGO"
    BAJA = "BAJA"


# Estados de un estudiante matriculado que cursa la carrera.
ESTADOS_CURSANDO = (EstadoLegajo.ACTIVO.value, EstadoLegajo.EN_RIESGO.value)


class TipoCarrera(str, Enum):
    ESPECIALIZACION = "ESPECIALIZACION"
    MAESTRIA = "MAESTRIA"
    DOCTORADO = "DOCTORADO"


DURACION_DIAS_POR_TIPO = {
    TipoCarrera.ESPECIALIZACION.value: 730,
    TipoCarrera.MAESTRIA.value: 1095,
    TipoCarrera.DOCTORADO.value: 1825,
}


class Semaforo(str, Enum):
    VERDE = "VERDE"
    AMARILLO = "AMARILLO"
    ROJO = "ROJO"


SEVERIDAD_SEMAFORO = {"VERDE": 0, "AMARILLO": 1, "ROJO": 2}


class TipoDocumento(str, Enum):
    FORMULARIO_PREINSCRIPCION = "formularioPreinscripcion"
    DOCUMENTO_IDENTIDAD = "documentoIdentidad"
    TITULO_GRADO = "tituloGrado"
    PARTIDA_NACIMIENTO = "partidaNacimiento"
    CONSTANCIA_CUIL_CUIT = "constanciaCuilCuit"
    TITULO_POSGRADO = "tituloPosgrado"
    FORMULARIO_BECA = "formularioBeca"


NOMBRES_DOCUMENTO = {
    TipoDocumento.FORMULARIO_PREINSCRIPCION.value: "Formulario de preinscripción firmado (escaneado)",
    TipoDocumento.DOCUMENTO_IDENTIDAD.value: "Copia DNI o Pasaporte",
    TipoDocumento.TITULO_GRADO.value: "Copia título de grado",
    TipoDocumento.PARTIDA_NACIMIENTO.value: "Partida de nacimiento",
    TipoDocumento.CONSTANCIA_CUIL_CUIT.value: "Constancia CUIT/CUIL",
    TipoDocumento.TITULO_POSGRADO.value: "Título de posgrado",
    TipoDocumento.FORMULARIO_BECA.value: "Formulario de beca firmado",
}


class EstadoSeminario(str, Enum):
    CURSANDO = "CURSANDO"
    APROBADO = "APROBADO"
    DESAPROBADO = "DESAPROBADO"


class TipoTrabajoFinal(str, Enum):
    TFI = "TFI"
    TESIS = "TESIS"


class EstadoEntrega(str, Enum):
    """Estado de cada versión del trabajo final que sube el alumno."""

    EN_CORRECCION = "EN_CORRECCION"
    OBSERVADA = "OBSERVADA"
    APROBADA = "APROBADA"
