import json
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent
RUTA_CACHE = RUTA_BASE / "datos" / "cache.json"


def asegurar_cache():
    RUTA_CACHE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not RUTA_CACHE.exists():
        RUTA_CACHE.write_text(
            "{}",
            encoding="utf-8",
        )


def guardar_datos_cache(datos):
    asegurar_cache()

    with RUTA_CACHE.open(
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=4,
        )


def cargar_cache():
    asegurar_cache()

    try:
        with RUTA_CACHE.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        datos = {}
        guardar_datos_cache(datos)

    if not isinstance(datos, dict):
        datos = {}
        guardar_datos_cache(datos)

    return datos


def buscar_cache(pregunta):
    datos = cargar_cache()

    return datos.get(pregunta)


def guardar_cache(pregunta, respuesta):
    datos = cargar_cache()

    datos[pregunta] = respuesta

    guardar_datos_cache(datos)


def limpiar_cache():
    guardar_datos_cache({})