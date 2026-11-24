"""Reglas de documentación requerida (RF-CORE-002)."""
from models.enums import NOMBRES_DOCUMENTO, TipoDocumento
from models.legajo import Legajo

DOCUMENTOS_OBLIGATORIOS = [
    TipoDocumento.FORMULARIO_PREINSCRIPCION.value,
    TipoDocumento.DOCUMENTO_IDENTIDAD.value,
    TipoDocumento.TITULO_GRADO.value,
    TipoDocumento.PARTIDA_NACIMIENTO.value,
    TipoDocumento.CONSTANCIA_CUIL_CUIT.value,
]


def documentos_requeridos(legajo: Legajo) -> list[str]:
    requeridos = list(DOCUMENTOS_OBLIGATORIOS)
    if (legajo.titulo_posgrado or "").strip():
        requeridos.append(TipoDocumento.TITULO_POSGRADO.value)
    if legajo.solicita_beca:
        requeridos.append(TipoDocumento.FORMULARIO_BECA.value)
    return requeridos


def documentos_faltantes(legajo: Legajo) -> list[str]:
    cargados = {d.tipo for d in legajo.documentos}
    return [t for t in documentos_requeridos(legajo) if t not in cargados]


def descripcion_faltantes(faltantes: list[str]) -> list[dict]:
    return [
        {"tipo": t, "nombre": NOMBRES_DOCUMENTO.get(t, t), "mensaje": "Documento obligatorio faltante"}
        for t in faltantes
    ]
