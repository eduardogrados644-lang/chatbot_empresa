from canales.whatsapp import (
    procesar_evento_whatsapp,
)
from derivacion import (
    buscar_solicitud_abierta,
    obtener_codigo_caso,
)

CLIENTE = "cliente_whatsapp_prueba"
EMPLEADO = "empleado_local"


def mostrar_evento(
    titulo,
    remitente,
    mensaje,
):
    print()
    print("=" * 60)
    print(titulo)
    print("=" * 60)

    print(
        "Remitente:",
        remitente,
    )

    print(
        "Mensaje:",
        mensaje,
    )

    salidas = procesar_evento_whatsapp(
        remitente,
        mensaje,
    )

    for salida in salidas:
        print()
        print(
            "→ Destino:",
            salida["destinatario_id"],
        )

        print(
            "  Tipo:",
            salida["tipo"],
        )

        print(
            "  Mensaje:",
            salida["mensaje"],
        )


def ejecutar_prueba():
    mostrar_evento(
        "1. CLIENTE PIDE ATENCIÓN HUMANA",
        CLIENTE,
        "quiero hablar con un asesor",
    )

    consulta = buscar_solicitud_abierta(
        CLIENTE
    )

    if consulta is None:
        print()
        print(
            "ERROR: no se creó el caso."
        )
        return

    codigo = obtener_codigo_caso(
        consulta
    )

    mostrar_evento(
        "2. EMPLEADO CONSULTA PENDIENTES",
        EMPLEADO,
        "pendientes",
    )

    mostrar_evento(
        "3. EMPLEADO TOMA EL CASO",
        EMPLEADO,
        codigo,
    )

    mostrar_evento(
        "4. EMPLEADO RESPONDE",
        EMPLEADO,
        (
            "Hola, soy el asistente que "
            "continuará con tu atención."
        ),
    )

    mostrar_evento(
        "5. CLIENTE RESPONDE",
        CLIENTE,
        (
            "Mi pedido llegó pero "
            "faltaba un producto."
        ),
    )

    mostrar_evento(
        "6. EMPLEADO REVISA EL CASO",
        EMPLEADO,
        "actual",
    )

    mostrar_evento(
        "7. EMPLEADO RESPONDE DE NUEVO",
        EMPLEADO,
        (
            "Entiendo. Voy a registrar "
            "el problema con tu pedido."
        ),
    )

    mostrar_evento(
        "8. EMPLEADO SOLICITA CIERRE",
        EMPLEADO,
        "cerrar",
    )

    mostrar_evento(
        "9. EMPLEADO CONFIRMA CIERRE",
        EMPLEADO,
        "si",
    )


if __name__ == "__main__":
    ejecutar_prueba()