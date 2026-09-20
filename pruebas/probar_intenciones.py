from servicios.detector_intencion import (
    detectar_intencion,
)

MENSAJES = [
    "quiero hablar con un asesor",
    "necesito a alguien real",
    "hay alguien que me pueda atender?",
    "quiero hablar con un acesor",
    "eso no responde mi pregunta",
    "sigo con el problema",
    "me llegó roto mi pedido",
    "me cobraron de más por mi compra",
    "cuál es el horario?",
    "aceptan yape?",
    "esto ya me cansó y siento que no avanzamos",
]


for mensaje in MENSAJES:
    resultado = detectar_intencion(
        mensaje
    )

    print()
    print("Mensaje:", mensaje)
    print("Intención:", resultado["intencion"])
    print("Categoría:", resultado["categoria"])
    print(
        "Requiere humano:",
        resultado["requiere_humano"],
    )
    print(
        "Ofrecer humano:",
        resultado["ofrecer_humano"],
    )
    print("Origen:", resultado["origen"])
    print(
        "Confianza:",
        resultado["confianza"],
    )