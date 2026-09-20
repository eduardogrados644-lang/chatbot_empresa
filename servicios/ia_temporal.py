from servicios.extractor_config_temporal import (
    extraer_configuracion,
)


def generar_respuesta(
    pregunta,
    contexto,
):
    return (
        f"Sobre tu consulta '{pregunta}', "
        f"esta es la información disponible: "
        f"{contexto}"
    )


def analizar_intencion(_mensaje):
    return None


def extraer_configuracion_empresa(texto):
    return extraer_configuracion(
        texto
    )


def resumir_consulta(
    mensaje,
    _contexto="",
):
    mensaje = " ".join(
        mensaje.split()
    )

    limite = 160

    if len(mensaje) <= limite:
        return mensaje

    return (
        mensaje[:limite].rstrip()
        + "..."
    )