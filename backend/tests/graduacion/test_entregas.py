"""Entregas del trabajo final: el alumno sube versiones y el CPR las corrige."""
from models.legajo import Legajo
from models.notificacion import Notificacion
from tests.conftest import PDF_MINIMO, auth, crear_alumno
from utils import hoy

MIO = "/api/v1/alumno/trabajo-final"


def subir(client, alumno, comentario="Primera versión completa", contenido=PDF_MINIMO):
    return client.post(
        f"{MIO}/entregas",
        files={"file": ("tfi.pdf", contenido, "application/pdf")},
        data={"comentario": comentario},
        headers=auth(alumno),
    )


def corregir(client, cpr, entrega_id, estado, devolucion=None, pdf=None):
    files = {"file": ("correccion.pdf", pdf, "application/pdf")} if pdf else None
    return client.patch(
        f"/api/v1/trabajos-finales/entregas/{entrega_id}/correccion",
        data={"estado": estado, **({"devolucion": devolucion} if devolucion else {})},
        files=files,
        headers=auth(cpr),
    )


def test_alumno_sube_entrega_y_avisa_al_cpr(client, db, alumno, cpr, emails_enviados):
    r = subir(client, alumno)
    assert r.status_code == 201, r.text
    assert r.json()["version"] == 1 and r.json()["estado"] == "EN_CORRECCION"

    tf = db.get(Legajo, alumno.legajo_id).trabajo_final
    db.refresh(tf)
    assert tf.fecha_ultimo_avance == hoy()  # cuenta como avance para el semáforo
    (aviso,) = [e for e in emails_enviados if e["para"] == cpr.email]
    assert "versión 1" in aviso["asunto"] and "Primera versión completa" in aviso["cuerpo"]

    # No puede subir otra mientras la anterior está en corrección.
    assert subir(client, alumno).status_code == 409


def test_ciclo_de_correccion_con_emails_al_alumno(client, db, alumno, cpr, emails_enviados):
    v1 = subir(client, alumno).json()
    # Observar exige devolución.
    assert corregir(client, cpr, v1["id"], "OBSERVADA").status_code == 422
    r = corregir(client, cpr, v1["id"], "OBSERVADA", "Falta el marco teórico.", pdf=PDF_MINIMO)
    assert r.status_code == 200, r.text
    assert r.json()["tieneCorreccionPdf"] is True
    assert corregir(client, cpr, v1["id"], "APROBADA").status_code == 409  # ya corregida

    al_alumno = [e for e in emails_enviados if e["para"] == alumno.email]
    assert "tiene observaciones" in al_alumno[-1]["cuerpo"]
    assert "Falta el marco teórico." in al_alumno[-1]["cuerpo"]
    assert "PDF con las correcciones" in al_alumno[-1]["cuerpo"]

    v2 = subir(client, alumno, comentario="Agregué el marco teórico").json()
    assert v2["version"] == 2
    assert corregir(client, cpr, v2["id"], "APROBADA", "Excelente trabajo.").status_code == 200
    assert "fue aprobada" in [e for e in emails_enviados if e["para"] == alumno.email][-1]["cuerpo"]
    assert subir(client, alumno).status_code == 409  # última entrega aprobada

    mio = client.get(MIO, headers=auth(alumno)).json()
    assert [e["version"] for e in mio["entregas"]] == [2, 1]
    assert mio["entregas"][1]["devolucionCpr"] == "Falta el marco teórico."
    assert mio["puedeEntregar"] is False

    listado = client.get("/api/v1/trabajos-finales", headers=auth(cpr)).json()
    assert listado[0]["entregas"] == 2 and listado[0]["ultimaEntrega"]["estado"] == "APROBADA"

    db.expire_all()
    tipos = {n.tipo for n in db.query(Notificacion).all()}
    assert {"ENTREGA_TF_RECIBIDA", "ENTREGA_TF_CORREGIDA"} <= tipos


def test_permisos_de_entregas(client, db, catalogo, alumno, cpr, coordinador, docente):
    entrega = subir(client, alumno).json()
    otro = crear_alumno(db, catalogo, dni="40999888")

    archivo = f"/api/v1/entregas/{entrega['id']}/archivo"
    assert client.get(archivo, headers=auth(alumno)).status_code == 200
    assert client.get(archivo, headers=auth(cpr)).status_code == 200
    assert client.get(archivo, headers=auth(coordinador)).status_code == 200
    assert client.get(archivo, headers=auth(otro)).status_code == 403
    assert client.get(archivo, headers=auth(docente)).status_code == 403
    assert client.get(archivo).status_code == 401

    # Solo el CPR corrige (BR-004); el alumno no puede usar endpoints del CPR.
    assert corregir(client, coordinador, entrega["id"], "APROBADA").status_code == 403
    assert corregir(client, docente, entrega["id"], "APROBADA").status_code == 403
    assert corregir(client, alumno, entrega["id"], "APROBADA").status_code == 403
    assert client.get("/api/v1/trabajos-finales", headers=auth(alumno)).status_code == 403
    # El CPR no sube entregas en nombre del alumno.
    assert subir(client, cpr).status_code == 403


def test_sin_trabajo_final_registrado_no_puede_entregar(client, db, catalogo):
    sin_tf = crear_alumno(db, catalogo, dni="40555666", con_tf=False)
    mio = client.get(MIO, headers=auth(sin_tf)).json()
    assert mio["trabajoFinal"] is None and mio["puedeEntregar"] is False
    assert "todavía no registró" in mio["motivoNoPuedeEntregar"]
    assert subir(client, sin_tf).status_code == 409


def test_entrega_valida_pdf(client, alumno):
    assert subir(client, alumno, contenido=b"no soy un pdf").status_code == 400
