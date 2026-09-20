import json
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent

RUTA_SESIONES = (
    RUTA_BASE
    / "datos"
    / "sesiones.json"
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


def obtener_sesion(usuario_id):
    sesiones = cargar_sesiones()

    return sesiones.get(
        usuario_id,
        {},
    )


def actualizar_sesion(
    usuario_id,
    nuevos_datos,
):
    sesiones = cargar_sesiones()

    sesion = sesiones.get(
        usuario_id,
        {},
    )

    sesion.update(
        nuevos_datos
    )

    sesiones[usuario_id] = sesion

    guardar_sesiones(
        sesiones
    )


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
    sesion = obtener_sesion(
        usuario_id
    )

    if not sesion.get(
        "esperando_confirmacion_humana",
        False,
    ):
        return None

    return sesion


def limpiar_oferta_humana(usuario_id):
    sesiones = cargar_sesiones()

    sesion = sesiones.get(
        usuario_id
    )

    if not isinstance(sesion, dict):
        return

    sesion[
        "esperando_confirmacion_humana"
    ] = False

    campos = (
        "mensaje_origen",
        "motivo",
        "intencion",
        "categoria",
        "origen",
        "confianza",
    )

    for campo in campos:
        sesion.pop(
            campo,
            None,
        )

    sesiones[usuario_id] = sesion

    guardar_sesiones(
        sesiones
    )


def obtener_fallos(usuario_id):
    sesion = obtener_sesion(
        usuario_id
    )

    return sesion.get(
        "fallos_consecutivos",
        0,
    )


def incrementar_fallos(usuario_id):
    fallos = obtener_fallos(
        usuario_id
    )

    fallos += 1

    actualizar_sesion(
        usuario_id,
        {
            "fallos_consecutivos": fallos,
        },
    )

    return fallos


def reiniciar_fallos(usuario_id):
    actualizar_sesion(
        usuario_id,
        {
            "fallos_consecutivos": 0,
        },
    )