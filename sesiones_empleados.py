import json
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent

RUTA_SESIONES = (
    RUTA_BASE
    / "datos"
    / "sesiones_empleados.json"
)


def asegurar_archivo():
    RUTA_SESIONES.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not RUTA_SESIONES.exists():
        RUTA_SESIONES.write_text(
            "{}",
            encoding="utf-8",
        )


def cargar_sesiones():
    asegurar_archivo()

    try:
        with RUTA_SESIONES.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        return {}

    if not isinstance(datos, dict):
        return {}

    return datos


def guardar_sesiones(datos):
    asegurar_archivo()

    with RUTA_SESIONES.open(
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=4,
        )


def obtener_sesion(empleado_id):
    sesiones = cargar_sesiones()

    return sesiones.get(
        empleado_id,
        {},
    )


def actualizar_sesion(
    empleado_id,
    nuevos_datos,
):
    sesiones = cargar_sesiones()

    sesion = sesiones.get(
        empleado_id,
        {},
    )

    sesion.update(
        nuevos_datos
    )

    sesiones[empleado_id] = sesion

    guardar_sesiones(
        sesiones
    )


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


def obtener_cierre_pendiente(
    empleado_id,
):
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