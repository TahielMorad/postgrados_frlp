"""Saca las capturas de pantalla del manual de usuario desde la app local.

Requisitos:
- La app levantada con `docker compose up` (frontend en :5173, backend en :8000)
  con los datos semilla y EMAIL_BACKEND=console.
- Google Chrome instalado (se usa el del sistema: no se descargan navegadores).
- Playwright en un entorno aparte, fuera del repo, por ejemplo:
      uv venv ../manual-venv && uv pip install --python ../manual-venv playwright
      ../manual-venv/Scripts/python manual/fuente/generar_capturas.py

Datos de demo que crea en la base LOCAL (solo la primera vez):
- Un aspirante ficticio (DNI 39999001) que completa la documentación, se envía,
  y la coordinación revisa y aprueba: así se ve el email con credenciales y el
  primer ingreso con contraseña provisoria.
- Un segundo aspirante ficticio (DNI 39999002) que queda en Borrador con dos
  documentos, para la pantalla de documentación.
- Lucía (el primer aspirante) se matricula, el CPR registra su TFI y ella sube
  la versión 1, que queda "En corrección" para la captura del CPR.
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

FRONT = "http://localhost:5173"
API = "http://localhost:8000/api/v1"
RAIZ = Path(__file__).resolve().parents[2]
SALIDA = Path(__file__).resolve().parent / "capturas"

USUARIOS = {
    "coordinador": ("admin@fenix.test", "Admin1234!"),
    "docente": ("docente@fenix.test", "Docente1234!"),
    "cpr": ("cpr@fenix.test", "Cpr1234!"),
    "alumno": ("alumno@fenix.test", "Alumno1234!"),
}

ASPIRANTE = {
    "nombre": "Lucía",
    "apellido": "Demo",
    "nacionalidad": "Argentina",
    "tipoDocumento": "DNI",
    "numeroDocumento": "39999001",
    "telefonoMovil": "+54 221 5550001",
    "telefonoFijo": "",
    "emailPrincipal": "lucia.demo@example.com",
    "emailAlternativo": "lucia.demo.alt@example.com",
    "direccion": "Calle 50 Nro 1000",
    "ciudad": "La Plata",
    "provincia": "Buenos Aires",
    "pais": "Argentina",
    "tituloGrado": "Ingeniería en Sistemas de Información",
    "tituloPosgrado": "",
    "carreras": ["carrera-esp-sistemas-informacion"],
    "medioConocimiento": "Sitio web de la UTN",
    "motivacion": "Quiero especializarme en sistemas de información para mejorar la gestión de datos en mi organización.",
    "solicitaBeca": False,
    "porcentajeBeca": "",
}
DOCUMENTOS = [
    "formularioPreinscripcion",
    "documentoIdentidad",
    "tituloGrado",
    "partidaNacimiento",
    "constanciaCuilCuit",
]
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


# ── API ────────────────────────────────────────────────────────────────────

def api(metodo: str, ruta: str, cuerpo=None, token=None, legajo_token=None, multipart=None):
    headers = {}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if legajo_token:
        headers["X-Legajo-Token"] = legajo_token
    if multipart:
        limite = "----manual"
        partes = []
        for nombre, valor in multipart.items():
            if isinstance(valor, bytes):
                partes.append(
                    f'--{limite}\r\nContent-Disposition: form-data; name="{nombre}"; filename="{nombre}.pdf"\r\n'
                    "Content-Type: application/pdf\r\n\r\n".encode() + valor + b"\r\n"
                )
            else:
                partes.append(
                    f'--{limite}\r\nContent-Disposition: form-data; name="{nombre}"\r\n\r\n{valor}\r\n'.encode()
                )
        data = b"".join(partes) + f"--{limite}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={limite}"
    elif cuerpo is not None:
        data = json.dumps(cuerpo).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + ruta, data=data, headers=headers, method=metodo)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def token_de(rol: str) -> str:
    email, password = USUARIOS[rol]
    return api("POST", "/auth/login", {"email": email, "password": password})[1]["accessToken"]


def sql(consulta: str) -> str:
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "postgrado_user",
         "-d", "postgrado_dev", "-At", "-c", consulta],
        cwd=RAIZ, capture_output=True, text=True, check=True,
    ).stdout.strip()


# Segundo aspirante ficticio: queda siempre en Borrador con 2 de 5 documentos,
# para la captura de la pantalla de documentación.
ASPIRANTE_DOCS = {
    **ASPIRANTE,
    "nombre": "Martín",
    "numeroDocumento": "39999002",
    "emailPrincipal": "martin.demo@example.com",
    "emailAlternativo": "martin.demo.alt@example.com",
}


def preparar_aspirante(datos: dict = ASPIRANTE) -> dict:
    """Crea (o recupera) un aspirante ficticio. Devuelve id y token."""
    estado, r = api("POST", "/legajos", datos)
    if estado == 201:
        legajo = {"id": r["id"], "token": r["token"]}
        # Dos documentos subidos: la pantalla muestra subidos y faltantes.
        for tipo in DOCUMENTOS[:2]:
            api("POST", f"/legajos/{legajo['id']}/documentos",
                legajo_token=legajo["token"], multipart={"tipo": tipo, "file": PDF})
        return legajo
    fila = sql(f"select id || '|' || token_aspirante from legajos where dni = '{datos['numeroDocumento']}'")
    lid, tok = fila.split("|")
    return {"id": lid, "token": tok}


LUCIA_PASSWORD = "LuciaDemo2026!"


def _password_del_log() -> str | None:
    time.sleep(1)
    logs = subprocess.run(["docker", "compose", "logs", "--since", "2m", "backend"],
                          cwd=RAIZ, capture_output=True, text=True, encoding="utf-8").stdout
    encontrados = re.findall(r"Contraseña provisoria: (\S+)", logs)
    return encontrados[-1] if encontrados else None


def aprobar_aspirante(legajo: dict) -> str | None:
    """Completa documentos, envía y aprueba. Devuelve la contraseña provisoria
    del email (modo consola: log del backend) si la cuenta todavía no la cambió."""
    coord = token_de("coordinador")
    if sql(f"select estado from legajos where id = '{legajo['id']}'") == "BORRADOR":
        for tipo in DOCUMENTOS[2:]:
            api("POST", f"/legajos/{legajo['id']}/documentos",
                legajo_token=legajo["token"], multipart={"tipo": tipo, "file": PDF})
        api("POST", f"/legajos/{legajo['id']}/enviar", legajo_token=legajo["token"])
        api("PATCH", f"/legajos/{legajo['id']}/estado", {"estado": "EN_REVISION"}, token=coord)
        api("PATCH", f"/legajos/{legajo['id']}/estado", {"estado": "COMPLETADO"}, token=coord)
        return _password_del_log()
    provisoria = sql(
        f"select debe_cambiar_password from usuarios where email = '{ASPIRANTE['emailPrincipal']}'"
    )
    if provisoria == "t":
        # Re-ejecución: se pide una nueva contraseña provisoria (como haría la coordinación).
        api("POST", f"/legajos/{legajo['id']}/acceso-alumno", token=coord)
        return _password_del_log()
    return None


def preparar_entrega_lucia(legajo: dict, provisoria: str | None) -> None:
    """Lucía cambia su contraseña, se matricula, el CPR registra su TFI y ella
    sube la versión 1 (queda 'En corrección' para la captura del CPR)."""
    if provisoria:
        tok = api("POST", "/auth/login",
                  {"email": ASPIRANTE["emailPrincipal"], "password": provisoria})[1]["accessToken"]
        api("POST", "/auth/cambiar-password",
            {"passwordActual": provisoria, "passwordNueva": LUCIA_PASSWORD}, token=tok)
    coord = token_de("coordinador")
    if sql(f"select estado from legajos where id = '{legajo['id']}'") == "COMPLETADO":
        api("PATCH", f"/legajos/{legajo['id']}/estado", {"estado": "ACTIVO"}, token=coord)
    if not sql(f"select id from trabajos_finales where legajo_id = '{legajo['id']}'"):
        api("POST", "/trabajos-finales", {
            "legajoId": legajo["id"], "tipo": "TFI",
            "titulo": "Tablero de indicadores para la gestión de posgrados",
            "director": "Esp. Laura Jiménez", "codirector": None,
            "fechaAprobacionCpr": None, "numeroResolucion": None,
        }, token=token_de("cpr"))
    tok = api("POST", "/auth/login",
              {"email": ASPIRANTE["emailPrincipal"], "password": LUCIA_PASSWORD})[1]["accessToken"]
    if api("GET", "/alumno/trabajo-final", token=tok)[1]["puedeEntregar"]:
        api("POST", "/alumno/trabajo-final/entregas", token=tok,
            multipart={"file": PDF, "comentario": "Primera versión completa del TFI."})


# ── Navegador ──────────────────────────────────────────────────────────────

def captura(page: Page, nombre: str, completa: bool = False) -> None:
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(400)
    page.screenshot(path=str(SALIDA / f"{nombre}.png"), full_page=completa)
    print("  ✓", nombre)


def login(page: Page, email: str, password: str) -> None:
    page.goto(f"{FRONT}/login")
    page.evaluate("localStorage.clear()")
    page.goto(f"{FRONT}/login")
    page.fill("#email", email)
    page.fill("#password", password)
    page.get_by_role("button", name="Iniciar sesión").click()
    page.wait_for_load_state("networkidle")


def principal() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    print("Preparando datos de demo...")
    legajo = preparar_aspirante()
    borrador = preparar_aspirante(ASPIRANTE_DOCS)

    with sync_playwright() as p:
        navegador = p.chromium.launch(channel="chrome")
        ctx = navegador.new_context(viewport={"width": 1366, "height": 800}, locale="es-AR")
        page = ctx.new_page()

        print("Público y aspirante")
        page.goto(FRONT)
        captura(page, "01_inicio")
        page.goto(f"{FRONT}/cohortes")
        captura(page, "02_cohortes")
        page.goto(f"{FRONT}/inscripcion")
        captura(page, "03_inscripcion")
        captura(page, "03b_inscripcion_completa", completa=True)
        page.goto(f"{FRONT}/inscripcion/documentos?legajo={borrador['id']}&token={borrador['token']}")
        captura(page, "04_documentos", completa=True)
        page.goto(f"{FRONT}/login")
        captura(page, "05_login")

        print("Coordinación")
        login(page, *USUARIOS["coordinador"])
        captura(page, "10_legajos")
        page.goto(f"{FRONT}/coordinador/legajos/leg-2026-008")
        captura(page, "11_legajo_detalle", completa=True)
        page.get_by_role("button", name="Gestionar estado").first.click()
        captura(page, "12_modal_estado")
        page.keyboard.press("Escape")
        page.goto(f"{FRONT}/cohortes")
        captura(page, "13_cohortes_coordinacion")
        page.goto(f"{FRONT}/coordinador/seminarios")
        captura(page, "14_seminarios")
        page.goto(f"{FRONT}/coordinador/alertas")
        captura(page, "15_alertas")
        page.goto(f"{FRONT}/coordinador/dashboard")
        captura(page, "16_dashboard", completa=True)
        page.goto(f"{FRONT}/coordinador/sistema")
        captura(page, "17_sistema")

        print("Aprobación con credenciales de alumno")
        password = aprobar_aspirante(legajo)
        page.goto(f"{FRONT}/coordinador/legajos/{legajo['id']}")
        captura(page, "18_legajo_aprobado", completa=True)
        page.goto(f"{FRONT}/coordinador/sistema")
        captura(page, "19_emails_enviados", completa=True)

        print("Primer ingreso del alumno (contraseña provisoria)")
        if password:
            login(page, ASPIRANTE["emailPrincipal"], password)
            captura(page, "40_cambiar_password")
        preparar_entrega_lucia(legajo, password)

        print("Docente")
        login(page, *USUARIOS["docente"])
        captura(page, "20_mis_seminarios")
        page.goto(f"{FRONT}/docente/seminarios/sem-001")
        captura(page, "21_planilla", completa=True)

        print("CPR")
        login(page, *USUARIOS["cpr"])
        captura(page, "30_trabajos_finales")
        page.get_by_role("button", name="Corregir").first.click()
        page.wait_for_load_state("networkidle")
        captura(page, "31_entregas_cpr")
        page.get_by_role("dialog").get_by_role("button", name="Corregir").first.click()
        captura(page, "32_corregir_entrega")
        page.keyboard.press("Escape")

        print("Alumno")
        login(page, ASPIRANTE["emailPrincipal"], LUCIA_PASSWORD)
        captura(page, "41_mi_trabajo_final_en_correccion", completa=True)

        print("Vista móvil")
        movil = navegador.new_context(viewport={"width": 390, "height": 844}, locale="es-AR",
                                      device_scale_factor=2)
        pm = movil.new_page()
        pm.goto(f"{FRONT}/inscripcion")
        captura(pm, "50_movil_inscripcion")
        navegador.close()
    print(f"Listo: {SALIDA}")


if __name__ == "__main__":
    sys.exit(principal())
