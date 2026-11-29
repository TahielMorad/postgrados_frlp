"""Genera el PDF de preguntas frecuentes a partir del mismo contenido que
muestra la página /ayuda del sistema:

    frontend/src/features/ayuda/data/preguntas.json

Uso (desde la raíz del repo, solo biblioteca estándar de Python):

    python manual/fuente/generar_faq_pdf.py

Arma manual/fuente/faq.html y lo convierte a PDF con generar_pdf.sh
(Chrome/Edge headless). El PDF queda en manual/ y se copia a
frontend/public/ayuda/ para descargarlo desde la app.
"""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
DATOS = RAIZ / "frontend/src/features/ayuda/data/preguntas.json"
HTML_SALIDA = AQUI / "faq.html"
PDF = "Preguntas_Frecuentes_Sistema_Posgrados.pdf"

ETIQUETA_ROL = {
    "PUBLICO": "Aspirantes",
    "TODOS": "Todos",
    "COORDINADOR": "Coordinación",
    "DOCENTE": "Docentes",
    "CPR": "CPR",
    "ALUMNO": "Alumnos",
}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def texto(t: str) -> str:
    """Escapa HTML y convierte **negrita**."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(t))


def respuesta(p: dict) -> str:
    if p.get("pasos") or p.get("lista"):
        etiqueta = "ol" if p.get("pasos") else "ul"
        items = "".join(f"<li>{texto(r)}</li>" for r in p["respuesta"])
        return f"<{etiqueta}>{items}</{etiqueta}>"
    return "".join(f"<p>{texto(r)}</p>" for r in p["respuesta"])


def roles(p: dict) -> str:
    if "TODOS" in p["roles"]:
        return ""
    chips = "".join(f'<span class="rol">{ETIQUETA_ROL[r]}</span>' for r in p["roles"])
    return f'<div class="roles">{chips}</div>'


def armar_html(datos: dict) -> str:
    anio, mes, _ = datos["actualizado"].split("-")
    fecha = f"{MESES[int(mes) - 1]} de {anio}"
    secciones, indice = [], []
    for c in datos["categorias"]:
        preguntas = [p for p in datos["preguntas"] if p["categoria"] == c["id"]]
        if not preguntas:
            continue
        indice.append(
            f'<li><a href="#{c["id"]}">{html.escape(c["titulo"])}</a> '
            f'<span class="cant">{len(preguntas)}</span></li>'
        )
        bloques = "".join(
            f'<article class="pregunta" id="{p["id"]}">'
            f'<h3>{texto(p["pregunta"])}</h3>{roles(p)}{respuesta(p)}</article>'
            for p in preguntas
        )
        secciones.append(
            f'<section class="categoria" id="{c["id"]}">'
            f'<h2>{html.escape(c["titulo"])}</h2>{bloques}</section>'
        )
    return PLANTILLA.format(
        fecha=fecha,
        total=len(datos["preguntas"]),
        indice="".join(indice),
        secciones="".join(secciones),
    )


PLANTILLA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Preguntas frecuentes · Sistema de Posgrados UTN FRLP</title>
<style>
  @page {{ size: A4; margin: 16mm 16mm 18mm 16mm;
    @bottom-center {{ content: counter(page); font: 9pt "Segoe UI", system-ui, sans-serif; color: #6b7280; }} }}
  :root {{ --utn: #0b5e86; --utn-claro: #e8f3f9; --tinta: #111827; --gris: #4b5563; --borde: #d1d5db; }}
  body {{ font: 10.5pt/1.5 "Segoe UI", system-ui, -apple-system, sans-serif; color: var(--tinta); margin: 0; }}
  .encabezado {{ display: flex; align-items: center; gap: 4mm; border-bottom: 3px solid var(--utn); padding-bottom: 4mm; }}
  .encabezado img {{ height: 15mm; }}
  .encabezado .inst {{ font-size: 9pt; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--gris); line-height: 1.3; }}
  h1 {{ font-size: 24pt; margin: 6mm 0 2mm; }}
  .bajada {{ color: var(--gris); font-size: 11pt; margin: 0 0 5mm; }}
  .como {{ background: var(--utn-claro); border-left: 4px solid var(--utn); padding: 3mm 4mm; border-radius: 0 4px 4px 0; font-size: 10pt; margin-bottom: 5mm; }}
  .indice {{ columns: 2; column-gap: 10mm; list-style: none; padding: 0; margin: 0 0 4mm; }}
  .indice li {{ padding: 1mm 0; border-bottom: 1px dotted var(--borde); break-inside: avoid; }}
  .indice a {{ color: var(--tinta); text-decoration: none; font-weight: 600; }}
  .indice .cant {{ float: right; color: var(--gris); font-size: 9pt; }}
  .categoria {{ margin-top: 7mm; }}
  h2 {{ break-after: avoid; font-size: 15pt; color: var(--utn); margin: 0 0 4mm; padding-bottom: 2mm; border-bottom: 2px solid var(--utn); }}
  .pregunta {{ break-inside: avoid; border: 1px solid var(--borde); border-radius: 6px; padding: 3mm 4mm; margin-bottom: 3mm; }}
  .pregunta h3 {{ font-size: 11pt; margin: 0 0 1.5mm; }}
  .pregunta h3::before {{ content: "P. "; color: var(--utn); }}
  .pregunta p {{ margin: 0 0 1.5mm; }}
  .pregunta ol, .pregunta ul {{ margin: 0 0 1.5mm; padding-left: 6mm; }}
  .pregunta li {{ margin-bottom: .8mm; }}
  .roles {{ margin: 0 0 1.5mm; }}
  .rol {{ display: inline-block; font-size: 8pt; font-weight: 600; color: #075985; background: #f0f9ff; border: 1px solid #7dd3fc; border-radius: 99px; padding: 0 2.2mm; margin-right: 1mm; }}
  .pie {{ margin-top: 6mm; font-size: 9pt; color: var(--gris); }}
</style>
</head>
<body>
<header class="encabezado">
  <img src="../../frontend/public/utn-logo.png" alt="">
  <div class="inst">Universidad Tecnológica Nacional<br>Facultad Regional La Plata · Sistema de Posgrados</div>
</header>
<h1>Preguntas frecuentes</h1>
<p class="bajada">Respuestas rápidas a las dudas más comunes mientras usás el sistema. {total} preguntas · actualizado en {fecha}.</p>
<div class="como"><strong>¿Cómo usar esta guía?</strong> Buscá el tema de tu duda en el índice. Cada pregunta indica para qué rol aplica (si no indica nada, aplica a todos). Esta misma guía está dentro del sistema, en el menú <strong>Ayuda</strong>, con un buscador.</div>
<ul class="indice">{indice}</ul>
<p class="pie">Para el paso a paso completo, con capturas de cada pantalla, consultá el <strong>Manual de usuario</strong> (también disponible en Ayuda).</p>
{secciones}
</body>
</html>
"""


def principal() -> int:
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    HTML_SALIDA.write_text(armar_html(datos), encoding="utf-8")
    print(f"HTML generado: {HTML_SALIDA.relative_to(RAIZ)}")
    sh = shutil.which("sh") or shutil.which("bash")
    if not sh:
        print("No se encontró 'sh': corré  sh manual/fuente/generar_pdf.sh faq.html " + PDF)
        return 1
    return subprocess.call([sh, str(AQUI / "generar_pdf.sh"), "faq.html", PDF])


if __name__ == "__main__":
    sys.exit(principal())
