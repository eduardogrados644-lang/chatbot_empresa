"""Caché de respuestas con vencimiento, aislamiento por cliente y guardado seguro.

Las entradas de versiones anteriores no se reutilizan porque la clave
incluye usuario, pregunta y colección RAG activa.
"""

import hashlib
import json
import os
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from servicios.versionado_rag import leer_coleccion_activa, validar_coleccion

RUTA_BASE = Path(__file__).resolve().parent
RUTA_CACHE = RUTA_BASE / "datos" / "cache.json"

# Tiempo máximo que se reutiliza una respuesta: 15 minutos.
TTL_CACHE_SEGUNDOS = 900

_BLOQUEO_HILOS = threading.RLock()
_PREFIJO_ENTRADA = "v3:"


def _ruta_bloqueo():
    return RUTA_CACHE.parent / ".cache.lock"


def _bloquear_archivo(archivo):
    limite = time.monotonic() + 30

    while True:
        try:
            archivo.seek(0)

            if os.name == "nt":
                import msvcrt

                msvcrt.locking(
                    archivo.fileno(),
                    msvcrt.LK_NBLCK,
                    1,
                )
            else:
                import fcntl

                fcntl.flock(
                    archivo.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB,
                )

            return
        except OSError as error:
            if time.monotonic() >= limite:
                raise TimeoutError(
                    "No se pudo bloquear la caché en 30 segundos."
                ) from error

            time.sleep(0.1)


def _desbloquear_archivo(archivo):
    archivo.seek(0)

    if os.name == "nt":
        import msvcrt

        msvcrt.locking(
            archivo.fileno(),
            msvcrt.LK_UNLCK,
            1,
        )
    else:
        import fcntl

        fcntl.flock(
            archivo.fileno(),
            fcntl.LOCK_UN,
        )


@contextmanager
def _acceso_exclusivo():
    with _BLOQUEO_HILOS:
        RUTA_CACHE.parent.mkdir(parents=True, exist_ok=True)

        with _ruta_bloqueo().open("a+b") as archivo:
            archivo.seek(0, os.SEEK_END)

            if archivo.tell() == 0:
                archivo.write(b"1")
                archivo.flush()

            _bloquear_archivo(archivo)

            try:
                yield
            finally:
                _desbloquear_archivo(archivo)


def _guardar_atomico(datos):
    if not isinstance(datos, dict):
        raise TypeError("La caché debe ser un diccionario.")

    RUTA_CACHE.parent.mkdir(parents=True, exist_ok=True)
    temporal = None

    try:
        descriptor, temporal = tempfile.mkstemp(
            prefix=".cache_",
            suffix=".tmp",
            dir=str(RUTA_CACHE.parent),
        )

        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(
                datos,
                archivo,
                ensure_ascii=False,
                indent=4,
            )
            archivo.flush()
            os.fsync(archivo.fileno())

        os.replace(temporal, RUTA_CACHE)
    finally:
        if temporal is not None and os.path.exists(temporal):
            os.unlink(temporal)


def _asegurar_interno():
    if not RUTA_CACHE.exists():
        _guardar_atomico({})


def _cargar_interno():
    _asegurar_interno()

    try:
        with RUTA_CACHE.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(
            "El archivo cache.json está dañado y se conservó sin cambios."
        ) from error

    if not isinstance(datos, dict):
        raise TypeError("cache.json debe contener un objeto JSON.")

    return datos


def asegurar_cache():
    with _acceso_exclusivo():
        _asegurar_interno()


def cargar_cache():
    with _acceso_exclusivo():
        return _cargar_interno()


def guardar_datos_cache(datos):
    if not isinstance(datos, dict):
        raise TypeError("Los datos de caché deben ser un diccionario.")

    with _acceso_exclusivo():
        # Nunca sobrescribir un archivo previo que esté dañado.
        _cargar_interno()
        _guardar_atomico(datos)


def _clave_para(pregunta, usuario_id, version_rag=None):
    if not isinstance(pregunta, str):
        raise TypeError("La pregunta debe ser texto.")

    if usuario_id is None:
        # La interfaz antigua sin usuario no debe compartir respuestas.
        return None

    identificador = str(usuario_id)

    if not pregunta.strip() or not identificador.strip():
        return None

    version = (
        leer_coleccion_activa()
        if version_rag is None
        else validar_coleccion(version_rag)
    )
    contenido = json.dumps(
        [identificador, pregunta, version],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    digest = hashlib.sha256(contenido).hexdigest()
    return _PREFIJO_ENTRADA + digest


def _entradas_validas(datos, ahora):
    """Descarta entradas antiguas, incompletas o vencidas."""
    vigentes = {}

    for clave, entrada in datos.items():
        if not isinstance(clave, str):
            continue

        if not clave.startswith(_PREFIJO_ENTRADA):
            continue

        if not isinstance(entrada, dict):
            continue

        respuesta = entrada.get("respuesta")
        vence = entrada.get("vence")

        if not isinstance(respuesta, str):
            continue

        if type(vence) not in (int, float):
            continue

        if vence <= ahora:
            continue

        vigentes[clave] = entrada

    return vigentes


def buscar_cache(pregunta, usuario_id=None):
    clave = _clave_para(pregunta, usuario_id)

    if clave is None:
        return None

    with _acceso_exclusivo():
        datos = _cargar_interno()
        entrada = _entradas_validas(datos, time.time()).get(clave)

        if entrada is None:
            return None

        return entrada["respuesta"]


def guardar_cache(pregunta, respuesta, usuario_id=None, version_rag=None):
    # No guardar respuestas calculadas con un índice ya reemplazado.
    if version_rag is not None:
        validar_coleccion(version_rag)
        if version_rag != leer_coleccion_activa():
            return

    clave = _clave_para(pregunta, usuario_id, version_rag)

    if not isinstance(respuesta, str):
        raise TypeError("La respuesta debe ser texto.")

    if clave is None or not respuesta.strip():
        return

    with _acceso_exclusivo():
        datos = _cargar_interno()
        ahora = time.time()
        vigentes = _entradas_validas(datos, ahora)

        vigentes[clave] = {
            "respuesta": respuesta,
            "vence": ahora + TTL_CACHE_SEGUNDOS,
        }

        _guardar_atomico(vigentes)


def limpiar_cache():
    with _acceso_exclusivo():
        # Ante un archivo dañado, bloquear la limpieza para no perder pruebas.
        _cargar_interno()
        _guardar_atomico({})
