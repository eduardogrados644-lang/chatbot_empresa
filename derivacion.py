
import json
import os
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import UTC_OFFSET_HORAS
from config_sistema import (
    DIGITOS_CASO,
    PREFIJO_CASO,
)

# ==========================================
# CONFIGURACION
# ==========================================

RUTA_BASE = Path(__file__).resolve().parent
RUTA_DATOS = RUTA_BASE / "datos"

RUTA_PENDIENTES = (
    RUTA_DATOS / "consultas_pendientes.json"
)

RUTA_RESUELTAS = (
    RUTA_DATOS / "consultas_resueltas.json"
)

ZONA_HORARIA = timezone(
    timedelta(hours=UTC_OFFSET_HORAS)
)

ESTADOS_ABIERTOS = (
    "pendiente",
    "en_atencion",
)

# Control de acceso entre hilos
_BLOQUEO_HILOS = threading.RLock()
_ESTADO_HILO = threading.local()


# ==========================================
# SEGURIDAD DE ARCHIVOS
# ==========================================

def _ruta_bloqueo():
    return RUTA_DATOS / ".derivacion.lock"


def _ruta_transaccion():
    return (
        RUTA_DATOS /
        ".derivacion_transaccion.json"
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
                    "No se pudo obtener el bloqueo "
                    "de los datos en 30 segundos."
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


def _guardar_lista_atomica(ruta, datos):
    ruta = Path(ruta)

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    archivo_temporal = None

    try:
        descriptor, archivo_temporal = (
            tempfile.mkstemp(
                prefix="." + ruta.name + ".",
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

        # Reemplazo atomico del archivo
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


def _asegurar_archivo(ruta):
    ruta = Path(ruta)

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not ruta.exists():
        _guardar_lista_atomica(
            ruta,
            [],
        )


def _cargar_lista_sin_bloqueo(ruta):
    ruta = Path(ruta)

    _asegurar_archivo(ruta)

    try:
        with ruta.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as error:
        raise ValueError(
            f"Archivo JSON dañado: {ruta}. "
            "Se ha conservado sin modificar."
        ) from error

    # CORRECCION: TypeError
    if not isinstance(datos, list):
        raise TypeError(
            f"El archivo {ruta} no contiene "
            "una lista JSON. No se modificó."
        )

    return datos


def _recuperar_transaccion():
    ruta = _ruta_transaccion()

    if not ruta.exists():
        return

    try:
        with ruta.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            transaccion = json.load(archivo)

    except (
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as error:
        raise RuntimeError(
            "El registro de recuperación está "
            "dañado. No se modificaron los "
            "archivos de casos."
        ) from error

    if (
        not isinstance(transaccion, dict)
        or transaccion.get("version") != 1
        or not isinstance(
            transaccion.get("pendientes"),
            list,
        )
        or not isinstance(
            transaccion.get("resueltas"),
            list,
        )
    ):
        raise RuntimeError(
            "La transacción pendiente no tiene "
            "un formato válido."
        )

    # Completar el cierre interrumpido
    _guardar_lista_atomica(
        RUTA_PENDIENTES,
        transaccion["pendientes"],
    )

    _guardar_lista_atomica(
        RUTA_RESUELTAS,
        transaccion["resueltas"],
    )

    ruta.unlink()


@contextmanager
def _acceso_exclusivo():
    with _BLOQUEO_HILOS:

        profundidad = getattr(
            _ESTADO_HILO,
            "profundidad",
            0,
        )

        # Permitir llamadas internas anidadas
        if profundidad > 0:
            _ESTADO_HILO.profundidad += 1

            try:
                yield
            finally:
                _ESTADO_HILO.profundidad -= 1

            return

        RUTA_DATOS.mkdir(
            parents=True,
            exist_ok=True,
        )

        with _ruta_bloqueo().open(
            "a+b",
        ) as archivo_bloqueo:

            archivo_bloqueo.seek(
                0,
                os.SEEK_END,
            )

            if archivo_bloqueo.tell() == 0:
                archivo_bloqueo.write(b"1")
                archivo_bloqueo.flush()

            _bloquear_archivo(
                archivo_bloqueo
            )

            _ESTADO_HILO.profundidad = 1

            try:
                _recuperar_transaccion()
                yield

            finally:
                _ESTADO_HILO.profundidad = 0

                _desbloquear_archivo(
                    archivo_bloqueo
                )


def asegurar_archivo(ruta):
    with _acceso_exclusivo():
        _asegurar_archivo(ruta)


def guardar_lista(ruta, datos):
    # CORRECCION: TypeError
    if not isinstance(datos, list):
        raise TypeError(
            "Los datos deben ser una lista."
        )

    with _acceso_exclusivo():
        _guardar_lista_atomica(
            ruta,
            datos,
        )


def cargar_lista(ruta):
    with _acceso_exclusivo():
        return _cargar_lista_sin_bloqueo(
            ruta
        )


def _guardar_cierre_seguro(
    pendientes,
    resueltas,
):
    # Guardar primero el plan completo
    transaccion = {
        "version": 1,
        "pendientes": pendientes,
        "resueltas": resueltas,
    }

    _guardar_lista_atomica(
        _ruta_transaccion(),
        transaccion,
    )

    # Aplicar ambos cambios
    _guardar_lista_atomica(
        RUTA_PENDIENTES,
        pendientes,
    )

    _guardar_lista_atomica(
        RUTA_RESUELTAS,
        resueltas,
    )

    # Eliminar registro solo al completar
    _ruta_transaccion().unlink()


# ==========================================
# FECHAS Y CODIGOS
# ==========================================

def generar_codigo_caso(id_consulta):
    numero = str(id_consulta).zfill(
        DIGITOS_CASO
    )

    return f"{PREFIJO_CASO}-{numero}"


def obtener_codigo_caso(consulta):
    codigo = consulta.get("codigo")

    if codigo:
        return codigo

    return generar_codigo_caso(
        consulta.get("id", 0)
    )


def obtener_fecha_actual():
    return datetime.now(
        ZONA_HORARIA
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def crear_mensaje(origen, texto):
    return {
        "origen": origen,
        "texto": texto,
        "fecha": obtener_fecha_actual(),
    }


# ==========================================
# CONSULTAS Y BUSQUEDAS
# ==========================================

def _obtener_siguiente_id_interno():
    pendientes = _cargar_lista_sin_bloqueo(
        RUTA_PENDIENTES
    )

    resueltas = _cargar_lista_sin_bloqueo(
        RUTA_RESUELTAS
    )

    consultas = pendientes + resueltas

    ultimo_id = max(
        (
            consulta.get("id", 0)
            for consulta in consultas
        ),
        default=0,
    )

    return ultimo_id + 1


def obtener_siguiente_id():
    with _acceso_exclusivo():
        return _obtener_siguiente_id_interno()


def buscar_solicitud_abierta(usuario_id):
    with _acceso_exclusivo():
        consultas = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        for consulta in consultas:
            mismo_usuario = (
                consulta.get("usuario_id")
                == usuario_id
            )

            estado_abierto = (
                consulta.get("estado")
                in ESTADOS_ABIERTOS
            )

            if mismo_usuario and estado_abierto:
                return consulta

        return None


def obtener_consulta_pendiente(id_consulta):
    with _acceso_exclusivo():
        consultas = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        for consulta in consultas:
            if consulta.get("id") == id_consulta:
                return consulta

        return None


# ==========================================
# REGISTRAR CONSULTAS
# ==========================================

def registrar_consulta(
    pregunta,
    motivo,
    usuario_id="usuario_local",
    categoria="general",
    intencion="consulta_normal",
    origen_deteccion="sistema",
    confianza=0.0,
    resumen="",
):
    with _acceso_exclusivo():

        consultas = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        # Evitar casos abiertos duplicados
        for consulta in consultas:
            if (
                consulta.get("usuario_id")
                == usuario_id
                and consulta.get("estado")
                in ESTADOS_ABIERTOS
            ):
                return {
                    "id": consulta["id"],
                    "codigo": obtener_codigo_caso(
                        consulta
                    ),
                    "creada": False,
                    "estado": consulta["estado"],
                }

        nuevo_id = (
            _obtener_siguiente_id_interno()
        )

        codigo = generar_codigo_caso(
            nuevo_id
        )

        fecha_actual = obtener_fecha_actual()

        nueva_consulta = {
            "id": nuevo_id,
            "codigo": codigo,
            "usuario_id": usuario_id,
            "pregunta_inicial": pregunta,
            "intencion": intencion,
            "categoria": categoria,
            "motivo": motivo,
            "origen_deteccion": origen_deteccion,
            "confianza": confianza,
            "resumen": resumen or pregunta,
            "estado": "pendiente",
            "empleado_id": None,
            "fecha_creacion": fecha_actual,
            "fecha_ultimo_mensaje": fecha_actual,
            "mensajes": [
                crear_mensaje(
                    "usuario",
                    pregunta,
                )
            ],
        }

        consultas.append(
            nueva_consulta
        )

        _guardar_lista_atomica(
            RUTA_PENDIENTES,
            consultas,
        )

        return {
            "id": nuevo_id,
            "codigo": codigo,
            "creada": True,
            "estado": "pendiente",
        }


# ==========================================
# MENSAJES DEL CLIENTE
# ==========================================

def agregar_mensaje_usuario(
    usuario_id,
    mensaje,
):
    with _acceso_exclusivo():
        consultas = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        for consulta in consultas:
            mismo_usuario = (
                consulta.get("usuario_id")
                == usuario_id
            )

            estado_abierto = (
                consulta.get("estado")
                in ESTADOS_ABIERTOS
            )

            if not mismo_usuario or not estado_abierto:
                continue

            consulta.setdefault(
                "mensajes",
                [],
            )

            consulta["mensajes"].append(
                crear_mensaje(
                    "usuario",
                    mensaje,
                )
            )

            consulta["fecha_ultimo_mensaje"] = (
                obtener_fecha_actual()
            )

            _guardar_lista_atomica(
                RUTA_PENDIENTES,
                consultas,
            )

            return consulta

        return None


# ==========================================
# ATENCION DEL EMPLEADO
# ==========================================

def tomar_consulta(
    id_consulta,
    empleado_id,
):
    with _acceso_exclusivo():
        consultas = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        for consulta in consultas:
            if consulta.get("id") != id_consulta:
                continue

            if consulta.get("estado") == "pendiente":
                consulta["estado"] = "en_atencion"

                consulta["empleado_id"] = (
                    empleado_id
                )

                consulta["fecha_atencion"] = (
                    obtener_fecha_actual()
                )

                _guardar_lista_atomica(
                    RUTA_PENDIENTES,
                    consultas,
                )

            return consulta

        return None


def agregar_mensaje_empleado(
    id_consulta,
    empleado_id,
    mensaje,
):
    with _acceso_exclusivo():
        consultas = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        for consulta in consultas:
            if consulta.get("id") != id_consulta:
                continue

            if consulta.get("estado") != "en_atencion":
                return None

            if consulta.get("empleado_id") != empleado_id:
                return None

            consulta.setdefault(
                "mensajes",
                [],
            )

            consulta["mensajes"].append(
                crear_mensaje(
                    "empleado",
                    mensaje,
                )
            )

            consulta["fecha_ultimo_mensaje"] = (
                obtener_fecha_actual()
            )

            _guardar_lista_atomica(
                RUTA_PENDIENTES,
                consultas,
            )

            return consulta

        return None


# ==========================================
# CIERRE SEGURO DE CONSULTAS
# ==========================================

def resolver_consulta(
    id_consulta,
    empleado_id,
    mensaje_cierre="",
):
    with _acceso_exclusivo():
        pendientes = _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )

        resueltas = _cargar_lista_sin_bloqueo(
            RUTA_RESUELTAS
        )

        consulta_resuelta = None

        for consulta in pendientes:
            if consulta.get("id") != id_consulta:
                continue

            if consulta.get("estado") != "en_atencion":
                return None

            if consulta.get("empleado_id") != empleado_id:
                return None

            consulta_resuelta = consulta
            break

        if consulta_resuelta is None:
            return None

        if mensaje_cierre:
            consulta_resuelta.setdefault(
                "mensajes",
                [],
            )

            consulta_resuelta["mensajes"].append(
                crear_mensaje(
                    "empleado",
                    mensaje_cierre,
                )
            )

        pendientes.remove(
            consulta_resuelta
        )

        consulta_resuelta["estado"] = "resuelta"

        consulta_resuelta["fecha_resolucion"] = (
            obtener_fecha_actual()
        )

        resueltas.append(
            consulta_resuelta
        )

        # Ambos archivos se recuperan juntos
        _guardar_cierre_seguro(
            pendientes,
            resueltas,
        )

        return consulta_resuelta


# ==========================================
# LISTAR CONSULTAS
# ==========================================

def listar_consultas_pendientes():
    with _acceso_exclusivo():
        return _cargar_lista_sin_bloqueo(
            RUTA_PENDIENTES
        )
