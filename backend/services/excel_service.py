"""Excel con formato profesional (RF-REP-002).

- Headers en negrita
- Columnas con ancho ajustado al contenido
- Filtros automáticos habilitados
- Hoja adicional con metadatos (fecha de generación, filtros aplicados)
"""
from io import BytesIO
from typing import Any, Iterable

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from utils import ahora

ANCHO_MINIMO = 8
ANCHO_MAXIMO = 60
_FUENTE_HEADER = Font(bold=True, color="FFFFFF")
_RELLENO_HEADER = PatternFill("solid", fgColor="1E3A8A")
_PREFIJOS_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _sanear(valor: Any) -> Any:
    """Neutraliza textos que Excel interpretaría como fórmula (CSV/formula injection)."""
    if isinstance(valor, str) and valor.startswith(_PREFIJOS_FORMULA):
        return "'" + valor
    return valor


def _agregar_fila(hoja, valores: Iterable[Any]) -> None:
    """Agrega una fila con los textos saneados y siempre como texto, nunca fórmula."""
    hoja.append([_sanear(v) for v in valores])
    for celda in hoja[hoja.max_row]:
        if isinstance(celda.value, str):
            celda.data_type = "s"


def generar_excel(
    titulo_hoja: str,
    encabezados: list[str],
    filas: Iterable[Iterable[Any]],
    filtros: dict[str, str] | None = None,
    generado_por: str | None = None,
) -> bytes:
    libro = Workbook()
    hoja = libro.active
    hoja.title = titulo_hoja[:31]

    _agregar_fila(hoja, encabezados)
    for celda in hoja[1]:
        celda.font = _FUENTE_HEADER
        celda.fill = _RELLENO_HEADER
        celda.alignment = Alignment(vertical="center")

    anchos = [len(str(h)) for h in encabezados]
    cantidad = 0
    for fila in filas:
        valores = list(fila)
        _agregar_fila(hoja, valores)
        cantidad += 1
        for i, valor in enumerate(valores):
            largo = len(str(valor)) if valor is not None else 0
            if i < len(anchos) and largo > anchos[i]:
                anchos[i] = largo

    for i, ancho in enumerate(anchos, start=1):
        hoja.column_dimensions[get_column_letter(i)].width = min(
            max(ancho + 2, ANCHO_MINIMO), ANCHO_MAXIMO
        )
    hoja.auto_filter.ref = f"A1:{get_column_letter(len(encabezados))}{cantidad + 1}"
    hoja.freeze_panes = "A2"

    meta = libro.create_sheet("Metadatos")
    _agregar_fila(meta, ["Campo", "Valor"])
    for celda in meta[1]:
        celda.font = Font(bold=True)
    _agregar_fila(meta, ["Fecha de generación", ahora().strftime("%Y-%m-%d %H:%M:%S UTC")])
    _agregar_fila(meta, ["Generado por", generado_por or "-"])
    _agregar_fila(meta, ["Cantidad de registros", cantidad])
    if filtros:
        for clave, valor in filtros.items():
            _agregar_fila(meta, [f"Filtro: {clave}", valor])
    else:
        _agregar_fila(meta, ["Filtros aplicados", "Ninguno"])
    meta.column_dimensions["A"].width = 28
    meta.column_dimensions["B"].width = 50

    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()
