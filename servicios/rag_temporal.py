import json
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent.parent

RUTA_CONOCIMIENTO = (
    RUTA_BASE
    / "conocimiento"
    / "conocimiento_temporal.json"
)


def cargar_conocimiento():
    if not RUTA_CONOCIMIENTO.exists():
        return {}

    try:
        with RUTA_CONOCIMIENTO.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        return {}

    if not isinstance(datos, dict):
        return {}

    return datos


def consultar_rag(pregunta):
    conocimiento = cargar_conocimiento()

    for palabra, contenido in conocimiento.items():
        if palabra in pregunta:
            return {
                "encontrado": True,
                "contenido": contenido,
            }

    return {
        "encontrado": False,
        "contenido": "",
    }