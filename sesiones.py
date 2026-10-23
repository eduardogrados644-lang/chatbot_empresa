import json
import os
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

# ==========================================
# RUTAS Y BLOQUEOS
# ==========================================

RUTA_BASE = Path(__file__).resolve().parent
RUTA_SESIONES = RUTA_BASE / "datos" / "sesiones.json"

_BLOQUEO_HILOS = threading.RLock()


def _ruta_bloqueo():
    return RUTA_SESIONES.parent / ".sesiones.lock"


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
                    "No se pudo bloquear sesiones.json "
                    "en 30 segundos."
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
        RUTA_SESIONES.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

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


# ==========================================
# LECTURA Y GUARDADO SEGUROS
# ==========================================

def _guardar_atomico(datos):
    if not isinstance(datos, dict):
        raise TypeError(
            "Las sesiones deben ser un diccionario."
        )

    ruta = RUTA_SESIONES
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None

    try:
        descriptor, temporal = tempfile.mkstemp(
            prefix=".sesiones_",
            suffix=".tmp",
            dir=str(ruta.parent),
        )

        with os.fdopen(
            descriptor,
            "w",
            encoding="utf-8",
        ) as archivo:
            json.dump(
                datos,
                archivo,
                ensure_ascii=False,
                indent=4,
            )
            archivo.flush()
            os.fsync(archivo.fileno())

        os.replace(temporal, ruta)

    finally:
        if temporal is not None and os.path.exists(temporal):
            os.unlink(temporal)


def _asegurar_archivo_interno():
    RUTA_SESIONES.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not RUTA_SESIONES.exists():
        _guardar_atomico({})


def asegurar_archivo():
    with _acceso_exclusivo():
        _asegurar_archivo_interno()


def _cargar_sesiones_interno():
    _asegurar_archivo_interno()

    try:
        with RUTA_SESIONES.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(
            "sesiones.json esta danado. "
            "Se conservo su contenido original."
        ) from error

    if not isinstance(datos, dict):
        raise TypeError(
            "sesiones.json debe contener un objeto JSON."
        )

    return datos


def cargar_sesiones():
    with _acceso_exclusivo():
        return _cargar_sesiones_interno()


def guardar_sesiones(datos):
    if not isinstance(datos, dict):
        raise TypeError(
            "Las sesiones deben ser un diccionario."
        )

    with _acceso_exclusivo():
        # Si el archivo existente esta danado,
        # se rechaza el reemplazo.
        _cargar_sesiones_interno()
        _guardar_atomico(datos)


# ==========================================
# OPERACIONES DE SESION
# ==========================================

def _normalizar_usuario_id(usuario_id):
    if usuario_id is None:
        raise ValueError(
            "El identificador del usuario no puede ser None."
        )

    return str(usuario_id)


def _obtener_sesion_interna(sesiones, clave):
    sesion = sesiones.get(clave, {})

    if not isinstance(sesion, dict):
        raise TypeError(
            f"La sesion del usuario {clave} no es valida."
        )

    return sesion


def obtener_sesion(usuario_id):
    clave = _normalizar_usuario_id(usuario_id)

    with _acceso_exclusivo():
        sesiones = _cargar_sesiones_interno()
        return _obtener_sesion_interna(
            sesiones, clave
        ).copy()


def actualizar_sesion(usuario_id, nuevos_datos):
    if not isinstance(nuevos_datos, dict):
        raise TypeError(
            "Los nuevos datos deben ser un diccionario."
        )

    clave = _normalizar_usuario_id(usuario_id)

    with _acceso_exclusivo():
        sesiones = _cargar_sesiones_interno()
        sesion = _obtener_sesion_interna(sesiones, clave)
        sesion.update(nuevos_datos)
        sesiones[clave] = sesion
        _guardar_atomico(sesiones)


# ==========================================
# OFERTA DE ATENCION HUMANA
# ==========================================

def guardar_oferta_humana(
    usuario_id,
    mensaje_origen,
    motivo,
    categoria="general",
    origen="sistema",
    confianza=0.0,
):
    actualizar_sesion(
        usuario_id,
        {
            "esperando_confirmacion_humana": True,
            "mensaje_origen": mensaje_origen,
            "motivo": motivo,
            "intencion": motivo,
            "categoria": categoria,
            "origen": origen,
            "confianza": confianza,
        },
    )


def obtener_oferta_humana(usuario_id):
    sesion = obtener_sesion(usuario_id)

    if not sesion.get(
        "esperando_confirmacion_humana",
        False,
    ):
        return None

    return sesion


def limpiar_oferta_humana(usuario_id):
    clave = _normalizar_usuario_id(usuario_id)

    with _acceso_exclusivo():
        sesiones = _cargar_sesiones_interno()
        sesion = sesiones.get(clave)

        if sesion is None:
            return

        if not isinstance(sesion, dict):
            raise TypeError(
                f"La sesion del usuario {clave} no es valida."
            )

        sesion["esperando_confirmacion_humana"] = False

        campos = (
            "mensaje_origen",
            "motivo",
            "intencion",
            "categoria",
            "origen",
            "confianza",
        )

        for campo in campos:
            sesion.pop(campo, None)

        sesiones[clave] = sesion
        _guardar_atomico(sesiones)


# ==========================================
# CONTROL DE FALLOS CONSECUTIVOS
# ==========================================

def obtener_fallos(usuario_id):
    sesion = obtener_sesion(usuario_id)
    return sesion.get("fallos_consecutivos", 0)


def incrementar_fallos(usuario_id):
    clave = _normalizar_usuario_id(usuario_id)

    # Lectura, incremento y escritura se realizan
    # dentro del mismo bloqueo.
    with _acceso_exclusivo():
        sesiones = _cargar_sesiones_interno()
        sesion = _obtener_sesion_interna(sesiones, clave)
        fallos = sesion.get("fallos_consecutivos", 0)

        if isinstance(fallos, bool) or not isinstance(fallos, int):
            raise TypeError(
                "fallos_consecutivos debe ser un numero entero."
            )

        if fallos < 0:
            raise ValueError(
                "fallos_consecutivos no puede ser negativo."
            )

        fallos += 1
        sesion["fallos_consecutivos"] = fallos
        sesiones[clave] = sesion
        _guardar_atomico(sesiones)
        return fallos


def reiniciar_fallos(usuario_id):
    actualizar_sesion(
        usuario_id,
        {"fallos_consecutivos": 0},
    )
