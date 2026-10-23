"""Publicación atómica del nombre de la colección RAG activa.

Nunca borra colecciones Chroma. La ausencia del manifiesto mantiene
compatibilidad con la colección histórica ``empresa_kb``.
"""

import json
import os
import re
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent.parent
RUTA_MANIFIESTO = RUTA_BASE / "datos" / "rag_activo.json"
NOMBRE_INICIAL = "empresa_kb"
_PATRON = re.compile(r"^empresa_kb(?:_v_[a-z0-9_]+)?$")
_BLOQUEO_HILOS = threading.RLock()


def validar_coleccion(nombre):
    if not isinstance(nombre, str):
        raise TypeError("El nombre de colección debe ser texto.")
    if not _PATRON.fullmatch(nombre):
        raise ValueError("Nombre de colección RAG no permitido.")
    return nombre


def leer_coleccion_activa():
    if not RUTA_MANIFIESTO.exists():
        return NOMBRE_INICIAL

    try:
        with RUTA_MANIFIESTO.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("El manifiesto RAG está dañado; no se reemplazó.") from error

    if not isinstance(datos, dict) or "coleccion" not in datos:
        raise ValueError("El manifiesto RAG no tiene una colección válida.")

    try:
        return validar_coleccion(datos["coleccion"])
    except (TypeError, ValueError) as error:
        raise ValueError("El manifiesto RAG contiene una colección inválida.") from error


def _escribir_atomico(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        descriptor, temporal = tempfile.mkstemp(
            prefix=".rag_activo_", suffix=".tmp", dir=str(ruta.parent)
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and os.path.exists(temporal):
            os.unlink(temporal)


def publicar_coleccion_activa(nombre):
    nombre = validar_coleccion(nombre)
    # Un manifiesto ilegible requiere reparación explícita, no sobrescritura.
    leer_coleccion_activa()
    _escribir_atomico(RUTA_MANIFIESTO, {"version": 1, "coleccion": nombre})


def restaurar_coleccion_anterior(nombre, habia_manifiesto):
    validar_coleccion(nombre)
    if habia_manifiesto:
        _escribir_atomico(RUTA_MANIFIESTO, {"version": 1, "coleccion": nombre})
    else:
        RUTA_MANIFIESTO.unlink(missing_ok=True)


def _bloquear_archivo(archivo):
    limite = time.monotonic() + 30
    while True:
        try:
            archivo.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(archivo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(archivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except OSError as error:
            if time.monotonic() >= limite:
                raise TimeoutError("Otra sincronización sigue ejecutándose.") from error
            time.sleep(0.1)


def _desbloquear_archivo(archivo):
    archivo.seek(0)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(archivo.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(archivo.fileno(), fcntl.LOCK_UN)


@contextmanager
def bloqueo_sincronizacion():
    """Exclusión mutua entre sincronizaciones y reconstrucciones directas."""
    with _BLOQUEO_HILOS:
        RUTA_MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
        ruta_lock = RUTA_MANIFIESTO.parent / ".sincronizacion_rag.lock"
        with ruta_lock.open("a+b") as archivo:
            archivo.seek(0, os.SEEK_END)
            if archivo.tell() == 0:
                archivo.write(b"1")
                archivo.flush()
            _bloquear_archivo(archivo)
            try:
                yield
            finally:
                _desbloquear_archivo(archivo)
