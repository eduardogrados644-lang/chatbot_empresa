from canales.whatsapp import (
    procesar_evento_whatsapp,
)


def mostrar_salidas(salidas):
    for salida in salidas:
        print()
        print(
            "Destino:",
            salida["destinatario_id"],
        )
        print(
            "Tipo:",
            salida["tipo"],
        )
        print(
            "Mensaje:",
            salida["mensaje"],
        )


def probar_cliente(
    usuario_id,
    mensaje,
):
    print()
    print("=== CLIENTE ===")
    print("Usuario:", usuario_id)
    print("Mensaje:", mensaje)

    salidas = procesar_evento_whatsapp(
        usuario_id,
        mensaje,
    )

    mostrar_salidas(
        salidas
    )


def probar_empleado(
    empleado_id,
    mensaje,
):
    print()
    print("=== EMPLEADO ===")
    print("Empleado:", empleado_id)
    print("Mensaje:", mensaje)

    salidas = procesar_evento_whatsapp(
        empleado_id,
        mensaje,
    )

    mostrar_salidas(
        salidas
    )


if __name__ == "__main__":
    probar_cliente(
        "cliente_prueba_001",
        "quiero hablar con un asesor",
    )

    probar_empleado(
        "empleado_local",
        "pendientes",
    )