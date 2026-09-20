import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import UTC_OFFSET_HORAS
from config_sistema import (
    DIGITOS_CASO,
    PREFIJO_CASO,
)

RUTA_BASE = Path(__file__).resolve().parent
RUTA_DATOS = RUTA_BASE / "datos"

RUTA_PENDIENTES = (
    RUTA_DATOS
    / "consultas_pendientes.json"
)

RUTA_RESUELTAS = (
    RUTA_DATOS
    / "consultas_resueltas.json"
)

ZONA_HORARIA = timezone(
    timedelta(
        hours=UTC_OFFSET_HORAS
    )
)

ESTADOS_ABIERTOS = (
    "pendiente",
    "en_atencion",
)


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


def asegurar_archivo(ruta):
    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not ruta.exists():
        ruta.write_text(
            "[]",
            encoding="utf-8",
        )


def guardar_lista(ruta, datos):
    asegurar_archivo(ruta)

    with ruta.open(
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=4,
        )


def cargar_lista(ruta):
    asegurar_archivo(ruta)

    try:
        with ruta.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        datos = []
        guardar_lista(
            ruta,
            datos,
        )

    if not isinstance(datos, list):
        datos = []
        guardar_lista(
            ruta,
            datos,
        )

    return datos


def crear_mensaje(origen, texto):
    return {
        "origen": origen,
        "texto": texto,
        "fecha": obtener_fecha_actual(),
    }


def obtener_siguiente_id():
    pendientes = cargar_lista(
        RUTA_PENDIENTES
    )

    resueltas = cargar_lista(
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


def buscar_solicitud_abierta(usuario_id):
    consultas = cargar_lista(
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


def obtener_consulta_pendiente(
    id_consulta,
):
    consultas = cargar_lista(
        RUTA_PENDIENTES
    )

    for consulta in consultas:
        if consulta.get("id") == id_consulta:
            return consulta

    return None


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
    solicitud_abierta = (
        buscar_solicitud_abierta(
            usuario_id
        )
    )

    if solicitud_abierta is not None:
        return {
            "id": solicitud_abierta["id"],
            "codigo": obtener_codigo_caso(
                solicitud_abierta
            ),
            "creada": False,
            "estado": solicitud_abierta[
                "estado"
            ],
        }

    consultas = cargar_lista(
        RUTA_PENDIENTES
    )

    nuevo_id = obtener_siguiente_id()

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

    guardar_lista(
        RUTA_PENDIENTES,
        consultas,
    )

    return {
        "id": nuevo_id,
        "codigo": codigo,
        "creada": True,
        "estado": "pendiente",
    }


def agregar_mensaje_usuario(
    usuario_id,
    mensaje,
):
    consultas = cargar_lista(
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

        if (
            not mismo_usuario
            or not estado_abierto
        ):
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

        guardar_lista(
            RUTA_PENDIENTES,
            consultas,
        )

        return consulta

    return None


def tomar_consulta(
    id_consulta,
    empleado_id,
):
    consultas = cargar_lista(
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

            guardar_lista(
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
    consultas = cargar_lista(
        RUTA_PENDIENTES
    )

    for consulta in consultas:
        if consulta.get("id") != id_consulta:
            continue

        if (
            consulta.get("estado")
            != "en_atencion"
        ):
            return None

        if (
            consulta.get("empleado_id")
            != empleado_id
        ):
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

        guardar_lista(
            RUTA_PENDIENTES,
            consultas,
        )

        return consulta

    return None


def resolver_consulta(
    id_consulta,
    empleado_id,
    mensaje_cierre="",
):
    pendientes = cargar_lista(
        RUTA_PENDIENTES
    )

    resueltas = cargar_lista(
        RUTA_RESUELTAS
    )

    consulta_resuelta = None

    for consulta in pendientes:
        if consulta.get("id") != id_consulta:
            continue

        if (
            consulta.get("estado")
            != "en_atencion"
        ):
            return None

        if (
            consulta.get("empleado_id")
            != empleado_id
        ):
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

    consulta_resuelta["estado"] = (
        "resuelta"
    )

    consulta_resuelta["fecha_resolucion"] = (
        obtener_fecha_actual()
    )

    resueltas.append(
        consulta_resuelta
    )

    guardar_lista(
        RUTA_PENDIENTES,
        pendientes,
    )

    guardar_lista(
        RUTA_RESUELTAS,
        resueltas,
    )

    return consulta_resuelta


def listar_consultas_pendientes():
    return cargar_lista(
        RUTA_PENDIENTES
    )