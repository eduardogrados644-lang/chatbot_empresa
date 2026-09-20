from gestion_empleados import procesar_comando_empleado

NUMERO_EMPLEADO_LOCAL = "empleado_local"


def mostrar_ayuda():
    print()
    print("=== SISTEMA DE ATENCIÓN HUMANA ===")
    print("Comandos disponibles:")
    print("  pendientes")
    print("  ver <id>")
    print("  tomar <id>")
    print("  responder <id> <mensaje>")
    print("  cerrar <id> [mensaje final]")
    print("  ayuda")
    print("  salir")
    print()


def iniciar_sistema_empleado():
    mostrar_ayuda()

    while True:
        mensaje = input("Empleado: ").strip()

        if mensaje.lower() == "salir":
            print("Sistema de empleados cerrado.")
            break

        if mensaje.lower() == "ayuda":
            mostrar_ayuda()
            continue

        resultado = procesar_comando_empleado(
            mensaje,
            NUMERO_EMPLEADO_LOCAL,
        )

        print()
        print(
            "Sistema:",
            resultado["mensaje_empleado"],
        )

        if resultado.get("enviar_usuario"):
            print()
            print(
                "Mensaje para el cliente:",
                resultado["mensaje_usuario"],
            )

        print()


if __name__ == "__main__":
    iniciar_sistema_empleado()