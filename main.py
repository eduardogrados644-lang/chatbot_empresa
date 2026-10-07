from sincronizador import sincronizar


def preparar_rag():
    from servicios.rag import consultar_rag

    print()
    print("Inicializando buscador...")

    consultar_rag(
        "informacion general de la empresa"
    )

    print("Buscador listo.")


def iniciar_chatbot():
    sincronizar()

    preparar_rag()

    from chatbot import procesar_mensaje
    from config import (
        COMANDO_SALIR,
        MENSAJE_BIENVENIDA,
        NOMBRE_CHATBOT,
        NOMBRE_EMPRESA,
    )

    print()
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

    comando_salir = (
        str(COMANDO_SALIR)
        .strip()
        .lower()
    )

    while True:
        mensaje = input("Tú: ").strip()

        if not mensaje:
            continue

        if mensaje.lower() == comando_salir:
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