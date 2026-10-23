
import json
import os
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

# ==========================================
# CONFIGURACION
# ==========================================

RUTA_BASE = Path(__file__).resolve().parent

RUTA_SESIONES = (
    RUTA_BASE
    / "datos"
    / "sesiones_empleados.json"
)

_BLOQUEO_HILOS = threading.RLock()


# ==========================================
# PROTECCION DE ARCHIVOS
# ==========================================

def _ruta_bloqueo():
    return (
        RUTA_SESIONES.parent
        / ".sesiones_empleados.lock"
    )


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
                    "No se pudo acceder a las "
                    "sesiones de empleados. "
                    "Tiempo de espera agotado."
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

        with _ruta_bloqueo().open(
            "a+b",
        ) as archivo:

            # Preparar un byte para bloqueo
            archivo.seek(0)

            if not archivo.read(1):
                archivo.seek(0)
                archivo.write(b"1")
                archivo.flush()

            _bloquear_archivo(archivo)

            try:
                yield

            finally:
                _desbloquear_archivo(archivo)


# ==========================================
# GUARDADO ATOMICO
# ==========================================

def _guardar_atomico(datos):
    if not isinstance(datos, dict):
        raise TypeError(
            "Las sesiones deben ser un diccionario."
        )

    ruta = RUTA_SESIONES

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    archivo_temporal = None

    try:
        descriptor, archivo_temporal = (
            tempfile.mkstemp(
                prefix=".sesiones_empleados_",
                suffix=".tmp",
                dir=str(ruta.parent),
            )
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

        # Sustituir archivo solamente
        # cuando se terminó de escribir
        os.replace(
            archivo_temporal,
            ruta,
        )

    finally:
        if (
            archivo_temporal is not None
            and os.path.exists(archivo_temporal)
        ):
            os.unlink(archivo_temporal)


# ==========================================
# CREAR Y LEER SESIONES
# ==========================================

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

    except (
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as error:

        raise ValueError(
            "El archivo de sesiones de empleados "
            "está dañado. No se modificó."
        ) from error

    if not isinstance(datos, dict):
        raise TypeError(
            "El archivo de sesiones debe "
            "contener un diccionario JSON."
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

        # No sobrescribir archivos dañados
        _cargar_sesiones_interno()

        _guardar_atomico(datos)


# ==========================================
# OPERACIONES POR EMPLEADO
# ==========================================

def _normalizar_empleado_id(empleado_id):
    if empleado_id is None:
        raise ValueError(
            "El identificador del empleado "
            "no puede ser None."
        )

    return str(empleado_id)


def obtener_sesion(empleado_id):
    clave = _normalizar_empleado_id(
        empleado_id
    )

    with _acceso_exclusivo():
        sesiones = _cargar_sesiones_interno()

        sesion = sesiones.get(
            clave,
            {},
        )

        if not isinstance(sesion, dict):
            raise TypeError(
                "Los datos de la sesión del "
                f"empleado {clave} no son válidos."
            )

        return sesion.copy()


def actualizar_sesion(
    empleado_id,
    nuevos_datos,
):
    if not isinstance(nuevos_datos, dict):
        raise TypeError(
            "Los nuevos datos deben "
            "ser un diccionario."
        )

    clave = _normalizar_empleado_id(
        empleado_id
    )

    with _acceso_exclusivo():
        sesiones = _cargar_sesiones_interno()

        sesion = sesiones.get(
            clave,
            {},
        )

        if not isinstance(sesion, dict):
            raise TypeError(
                "La sesión del empleado "
                f"{clave} tiene un formato inválido."
            )

        sesion.update(
            nuevos_datos
        )

        sesiones[clave] = sesion

        _guardar_atomico(
            sesiones
        )


# ==========================================
# CASO ACTIVO
# ==========================================

def establecer_caso_activo(
    empleado_id,
    id_consulta,
):
    actualizar_sesion(
        empleado_id,
        {
            "caso_activo": id_consulta,
            "esperando_seleccion": False,
        },
    )


def obtener_caso_activo(empleado_id):
    sesion = obtener_sesion(
        empleado_id
    )

    return sesion.get(
        "caso_activo"
    )


def limpiar_caso_activo(empleado_id):
    actualizar_sesion(
        empleado_id,
        {
            "caso_activo": None,
        },
    )


# ==========================================
# SELECCION DE CASOS
# ==========================================

def activar_seleccion(empleado_id):
    actualizar_sesion(
        empleado_id,
        {
            "esperando_seleccion": True,
        },
    )


def desactivar_seleccion(empleado_id):
    actualizar_sesion(
        empleado_id,
        {
            "esperando_seleccion": False,
        },
    )


def esperando_seleccion(empleado_id):
    sesion = obtener_sesion(
        empleado_id
    )

    return sesion.get(
        "esperando_seleccion",
        False,
    )


# ==========================================
# CONFIRMACION DE CIERRE
# ==========================================

def solicitar_cierre(
    empleado_id,
    id_consulta,
):
    actualizar_sesion(
        empleado_id,
        {
            "confirmar_cierre": id_consulta,
        },
    )


def obtener_cierre_pendiente(empleado_id):
    sesion = obtener_sesion(
        empleado_id
    )

    return sesion.get(
        "confirmar_cierre"
    )


def cancelar_cierre(empleado_id):
    actualizar_sesion(
        empleado_id,
        {
            "confirmar_cierre": None,
        },
    )
