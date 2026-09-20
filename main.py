from sincronizador import sincronizar_sistema


def iniciar_chatbot():
    resultado = sincronizar_sistema()

    from chatbot import procesar_mensaje
    from config import (
        COMANDO_SALIR,
        MENSAJE_BIENVENIDA,
        NOMBRE_CHATBOT,
        NOMBRE_EMPRESA,
    )

    if resultado["cambio_detectado"]:
        print(
            "Información empresarial actualizada."
        )

    print(
        f"=== {NOMBRE_CHATBOT.upper()} "
        f"| {NOMBRE_EMPRESA.upper()} ==="
    )

    print(MENSAJE_BIENVENIDA)

    print(
        f"Escribe '{COMANDO_SALIR}' "
        "para terminar."
    )

    print()

    while True:
        mensaje = input("Tú: ")

        if mensaje.lower() == COMANDO_SALIR:
            print(
                f"{NOMBRE_CHATBOT}: Hasta luego."
            )
            break

        respuesta = procesar_mensaje(
            mensaje
        )

        print(
            f"{NOMBRE_CHATBOT}:",
            respuesta,
        )


if __name__ == "__main__":
    iniciar_chatbot()