from chatbot import procesar_mensaje

pruebas = (
    (
        "prueba_ubicacion_general",
        "Donde estan ubicados?",
    ),
    (
        "prueba_tienda_principal",
        "Cual es la tienda principal?",
    ),
    (
        "prueba_otra_direccion",
        "Cual es la otra direccion?",
    ),
    (
        "prueba_pago",
        "Cuales son sus metodos de pago?",
    ),
    (
        "prueba_yape",
        "Tienen Yape?",
    ),
    (
        "prueba_horario",
        "Cual es su horario?",
    ),
    (
        "prueba_stock",
        "Tienen laptops en stock ahora?",
    ),
)


for usuario_id, pregunta in pruebas:
    print()
    print("=" * 60)
    print("USUARIO:", usuario_id)
    print("PREGUNTA:", pregunta)

    respuesta = procesar_mensaje(
        pregunta,
        usuario_id=usuario_id,
    )

    print("RESPUESTA:", respuesta)