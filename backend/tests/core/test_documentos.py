"""RF-CORE-002: gestión documental."""
import hashlib
import os

import pytest

from models.documento import Documento
from tests.conftest import PDF_MINIMO, auth, datos_inscripcion

OBLIGATORIOS = [
    "formularioPreinscripcion",
    "documentoIdentidad",
    "tituloGrado",
    "partidaNacimiento",
    "constanciaCuilCuit",
]


def crear_legajo(client, **override):
    r = client.post("/api/v1/legajos", json=datos_inscripcion(**override))
    assert r.status_code == 201, r.text
    return r.json()


def subir(client, legajo, tipo, contenido=PDF_MINIMO, nombre="doc.pdf", headers=None):
    return client.post(
        f"/api/v1/legajos/{legajo['id']}/documentos",
        files={"file": (nombre, contenido, "application/pdf")},
        data={"tipo": tipo},
        headers=headers if headers is not None else {"X-Legajo-Token": legajo["token"]},
    )


def test_upload_exitoso_guarda_uuid_y_checksum(client, db, catalogo):
    legajo = crear_legajo(client)
    r = subir(client, legajo, "tituloGrado", nombre="mi titulo.pdf")
    assert r.status_code == 201, r.text
    doc = db.get(Documento, r.json()["id"])
    assert doc.legajo_id == legajo["id"]
    assert doc.tipo == "tituloGrado"
    assert doc.checksum_sha256 == hashlib.sha256(PDF_MINIMO).hexdigest()
    assert doc.fecha_subida is not None
    # Nombre en disco = UUID, no el nombre original.
    assert os.path.basename(doc.path_storage) == f"{doc.id}.pdf"
    assert doc.nombre_original == "mi titulo.pdf"


def test_rechaza_no_pdf(client, catalogo):
    legajo = crear_legajo(client)
    r = subir(client, legajo, "tituloGrado", contenido=b"\xff\xd8\xff", nombre="foto.jpg")
    assert r.status_code == 400
    assert r.json()["detail"] == "Solo se aceptan archivos en formato PDF"


def test_rechaza_pdf_falso_por_magic_bytes(client, catalogo):
    legajo = crear_legajo(client)
    r = subir(client, legajo, "tituloGrado", contenido=b"no soy pdf", nombre="trucho.pdf")
    assert r.status_code == 400


def test_rechaza_mayor_a_5mb(client, catalogo):
    legajo = crear_legajo(client)
    grande = b"%PDF" + b"0" * (5 * 1024 * 1024)
    r = subir(client, legajo, "tituloGrado", contenido=grande)
    assert r.status_code == 413
    assert r.json()["detail"] == "El archivo es demasiado grande. Máximo permitido: 5MB"


def test_upload_sin_token_prohibido(client, catalogo):
    legajo = crear_legajo(client)
    r = subir(client, legajo, "tituloGrado", headers={})
    assert r.status_code == 403
    r = subir(client, legajo, "tituloGrado", headers={"X-Legajo-Token": "otro"})
    assert r.status_code == 403


def test_reemplazo_mismo_tipo(client, db, catalogo):
    legajo = crear_legajo(client)
    subir(client, legajo, "tituloGrado")
    subir(client, legajo, "tituloGrado", contenido=PDF_MINIMO + b"v2")
    assert db.query(Documento).filter(Documento.legajo_id == legajo["id"]).count() == 1


def test_envio_sin_documentos_completos_se_bloquea(client, catalogo):
    legajo = crear_legajo(client)
    for tipo in OBLIGATORIOS[:2]:
        subir(client, legajo, tipo)
    r = client.post(f"/api/v1/legajos/{legajo['id']}/enviar", headers={"X-Legajo-Token": legajo["token"]})
    assert r.status_code == 422
    faltantes = {f["tipo"] for f in r.json()["detail"]["faltantes"]}
    assert "tituloGrado" in faltantes and len(faltantes) == 3


def test_beca_y_posgrado_agregan_documentos_requeridos(client, catalogo):
    legajo = crear_legajo(client, solicitaBeca=True, porcentajeBeca="30", tituloPosgrado="Esp. en algo")
    r = client.get(f"/api/v1/legajos/{legajo['id']}/seguimiento", headers={"X-Legajo-Token": legajo["token"]})
    requeridos = r.json()["documentosRequeridos"]
    assert "formularioBeca" in requeridos and "tituloPosgrado" in requeridos


def test_envio_completo_pasa_a_pendiente_y_envia_email(client, db, catalogo):
    legajo = crear_legajo(client)
    for tipo in OBLIGATORIOS:
        assert subir(client, legajo, tipo).status_code == 201
    r = client.post(f"/api/v1/legajos/{legajo['id']}/enviar", headers={"X-Legajo-Token": legajo["token"]})
    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "PENDIENTE"
    assert r.json()["numeroSeguimiento"] == legajo["numeroSeguimiento"]
    from models.notificacion import Notificacion

    assert db.query(Notificacion).filter(Notificacion.tipo == "CONFIRMACION_INSCRIPCION").count() == 1
    # Una vez enviado, el aspirante ya no puede cambiar documentos.
    assert subir(client, legajo, "tituloGrado").status_code == 409


def test_download_requiere_autorizacion(client, catalogo, coordinador):
    legajo = crear_legajo(client)
    doc = subir(client, legajo, "tituloGrado").json()
    url = f"/api/v1/documentos/{doc['id']}/download"
    assert client.get(url).status_code == 401
    assert client.get(url, headers={"X-Legajo-Token": "otro"}).status_code == 403
    r = client.get(url, headers={"X-Legajo-Token": legajo["token"]})
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content == PDF_MINIMO
    assert client.get(url, headers=auth(coordinador)).status_code == 200


def test_docente_no_puede_descargar_documentos(client, catalogo, docente):
    legajo = crear_legajo(client)
    doc = subir(client, legajo, "tituloGrado").json()
    r = client.get(f"/api/v1/documentos/{doc['id']}/download", headers=auth(docente))
    assert r.status_code == 403


def _archivos_del_legajo(legajo):
    from services.file_storage_service import _raiz_storage

    carpeta = os.path.join(_raiz_storage(), legajo["id"])
    return set(os.listdir(carpeta)) if os.path.isdir(carpeta) else set()


def test_commit_fallido_borra_archivo_nuevo_y_conserva_el_anterior(client, db, catalogo, monkeypatch):
    legajo = crear_legajo(client)
    r = subir(client, legajo, "tituloGrado")
    assert r.status_code == 201
    antes = _archivos_del_legajo(legajo)
    checksum = db.get(Documento, r.json()["id"]).checksum_sha256

    def fallar():
        raise RuntimeError("commit roto")

    monkeypatch.setattr(db, "commit", fallar)
    nuevo = PDF_MINIMO + b"distinto"
    with pytest.raises(RuntimeError):
        subir(client, legajo, "tituloGrado", contenido=nuevo)
    monkeypatch.undo()
    assert _archivos_del_legajo(legajo) == antes
    db.expire_all()
    assert db.get(Documento, r.json()["id"]).checksum_sha256 == checksum


def test_integrity_error_responde_409_sin_huerfano(client, db, catalogo, monkeypatch):
    from sqlalchemy.exc import IntegrityError

    legajo = crear_legajo(client)

    def chocar():
        raise IntegrityError("INSERT", {}, Exception("uq_documentos_legajo_tipo"))

    monkeypatch.setattr(db, "commit", chocar)
    r = subir(client, legajo, "tituloGrado")
    monkeypatch.undo()
    assert r.status_code == 409
    assert "otro documento" in r.json()["detail"]
    assert _archivos_del_legajo(legajo) == set()
    assert db.query(Documento).count() == 0
