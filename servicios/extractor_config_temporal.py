import json
import re


def limpiar_valor(valor):
    return str(valor).strip().strip("\"'").strip()


def buscar_patron(texto, patrones):
    for patron in patrones:
        resultado = re.search(
            patron,
            texto,
            flags=re.IGNORECASE,
        )

        if resultado:
            return limpiar_valor(
                resultado.group(1)
            )

    return None


def buscar_en_json(texto):
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError:
        return {}

    if not isinstance(datos, dict):
        return {}

    resultado = {}

    for campo in (
        "nombre_empresa",
        "nombre_chatbot",
    ):
        valor = datos.get(campo)

        if valor:
            resultado[campo] = limpiar_valor(
                valor
            )

    return resultado


def extraer_configuracion(texto):
    datos = buscar_en_json(texto)

    patrones_empresa = [
        r'"nombre_empresa"\s*:\s*"([^"]+)"',
        r"nombre_empresa\s*[:\-]\s*([^\n]+)",
        r"nombre de la empresa\s*[:\-]\s*([^\n]+)",
        r"empresa\s*[:\-]\s*([^\n]+)",
    ]

    patrones_chatbot = [
        r'"nombre_chatbot"\s*:\s*"([^"]+)"',
        r"nombre_chatbot\s*[:\-]\s*([^\n]+)",
        r"nombre del chatbot\s*[:\-]\s*([^\n]+)",
        r"nombre del asistente\s*[:\-]\s*([^\n]+)",
    ]

    if "nombre_empresa" not in datos:
        nombre_empresa = buscar_patron(
            texto,
            patrones_empresa,
        )

        if nombre_empresa:
            datos["nombre_empresa"] = (
                nombre_empresa
            )

    if "nombre_chatbot" not in datos:
        nombre_chatbot = buscar_patron(
            texto,
            patrones_chatbot,
        )

        if nombre_chatbot:
            datos["nombre_chatbot"] = (
                nombre_chatbot
            )

    return datos