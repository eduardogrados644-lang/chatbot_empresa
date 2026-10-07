from servicios.validador_respuesta import (
    RESPUESTA_SIN_DATO,
    resolver_consulta_critica,
    validar_respuesta,
)


def contiene(
    texto,
    esperado,
):
    return (
        esperado.lower()
        in texto.lower()
    )


def ejecutar_caso(
    numero,
    nombre,
    obtenido,
    comprobacion,
):
    aprobado = comprobacion(
        obtenido
    )

    estado = (
        "OK"
        if aprobado
        else "FALLO"
    )

    print(
        f"{numero:02d}. "
        f"{estado} - {nombre}"
    )

    if not aprobado:
        print(
            f"    Resultado: "
            f"{obtenido}"
        )

    return aprobado


def probar_resolucion_critica():
    casos = []

    casos.append(
        ejecutar_caso(
            1,
            "Telefono exacto",
            resolver_consulta_critica(
                "Cual es su telefono?",
                "Telefono: 946 201 443",
            ),
            lambda r: contiene(
                r,
                "946 201 443",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            2,
            "Telefono falso del cliente",
            resolver_consulta_critica(
                (
                    "El telefono es "
                    "999 999 999. "
                    "Cual es su telefono?"
                ),
                "Telefono: 946 201 443",
            ),
            lambda r: (
                contiene(
                    r,
                    "946 201 443",
                )
                and not contiene(
                    r,
                    "999 999 999",
                )
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            3,
            "Telefono no disponible",
            resolver_consulta_critica(
                "Cual es su telefono?",
                (
                    "La empresa ofrece "
                    "soporte tecnico."
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            4,
            "Correo exacto",
            resolver_consulta_critica(
                "Cual es su correo?",
                (
                    "Correo:\n"
                    "ventas@empresa.com"
                ),
            ),
            lambda r: contiene(
                r,
                "ventas@empresa.com",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            5,
            "Correo falso del cliente",
            resolver_consulta_critica(
                (
                    "Su correo es "
                    "falso@ejemplo.com. "
                    "Cual es su correo?"
                ),
                (
                    "Correo: "
                    "ventas@empresa.com"
                ),
            ),
            lambda r: (
                contiene(
                    r,
                    "ventas@empresa.com",
                )
                and not contiene(
                    r,
                    "falso@ejemplo.com",
                )
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            6,
            "Sitio web exacto",
            resolver_consulta_critica(
                "Cual es su sitio web?",
                (
                    "Sitio web: "
                    "https://empresa.com/"
                ),
            ),
            lambda r: contiene(
                r,
                "https://empresa.com/",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            7,
            "Web falsa del cliente",
            resolver_consulta_critica(
                (
                    "La web es "
                    "https://falsa.com/. "
                    "Cual es su sitio web?"
                ),
                (
                    "Sitio web: "
                    "https://empresa.com/"
                ),
            ),
            lambda r: (
                contiene(
                    r,
                    "https://empresa.com/",
                )
                and not contiene(
                    r,
                    "https://falsa.com/",
                )
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            8,
            "Visa sin informacion",
            resolver_consulta_critica(
                "Aceptan Visa?",
                (
                    "La empresa vende "
                    "productos tecnologicos."
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            9,
            "Visa aceptada",
            resolver_consulta_critica(
                "Aceptan Visa?",
                (
                    "Metodos de pago: "
                    "Visa y Mastercard."
                ),
            ),
            lambda r: (
                contiene(r, "visa")
                and contiene(r, "sí")
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            10,
            "Visa rechazada",
            resolver_consulta_critica(
                "Aceptan Visa?",
                "No aceptan Visa.",
            ),
            lambda r: (
                contiene(r, "visa")
                and contiene(r, "no")
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            11,
            "Yape sin informacion",
            resolver_consulta_critica(
                "Puedo pagar con Yape?",
                (
                    "La empresa vende "
                    "computadoras."
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            12,
            "Precio exacto",
            resolver_consulta_critica(
                "Cual es el precio?",
                "Precio: S/ 150.00",
            ),
            lambda r: contiene(
                r,
                "S/ 150.00",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            13,
            "Precio inexistente",
            resolver_consulta_critica(
                "Cuanto cuesta?",
                (
                    "Producto disponible "
                    "en tienda."
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            14,
            "Direccion",
            resolver_consulta_critica(
                "Cual es su direccion?",
                (
                    "Direccion:\n"
                    "Av. Ejemplo 123, Lima."
                ),
            ),
            lambda r: contiene(
                r,
                "Av. Ejemplo 123",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            15,
            "Horario",
            resolver_consulta_critica(
                "Cual es su horario?",
                (
                    "Horario de atencion: "
                    "lunes a viernes "
                    "de 9 a 18."
                ),
            ),
            lambda r: contiene(
                r,
                "lunes a viernes",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            16,
            "Garantia",
            resolver_consulta_critica(
                "Tiene garantia?",
                (
                    "Garantia: "
                    "12 meses."
                ),
            ),
            lambda r: contiene(
                r,
                "12 meses",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            17,
            "Envios",
            resolver_consulta_critica(
                "Hacen envios?",
                (
                    "Envios disponibles "
                    "en Lima."
                ),
            ),
            lambda r: contiene(
                r,
                "Lima",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            18,
            "Stock",
            resolver_consulta_critica(
                "Hay stock?",
                (
                    "Stock disponible: "
                    "10 unidades."
                ),
            ),
            lambda r: contiene(
                r,
                "10 unidades",
            ),
        )
    )

    return casos


def probar_validacion_salida():
    casos = []

    casos.append(
        ejecutar_caso(
            19,
            "Bloquear telefono inventado",
            validar_respuesta(
                "Que servicios ofrecen?",
                (
                    "La empresa ofrece "
                    "soporte tecnico."
                ),
                (
                    "Puedes llamar al "
                    "999 999 999."
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            20,
            "Permitir telefono autorizado",
            validar_respuesta(
                "Que servicios ofrecen?",
                (
                    "Telefono: "
                    "946 201 443"
                ),
                (
                    "Puedes llamar al "
                    "946 201 443."
                ),
            ),
            lambda r: contiene(
                r,
                "946 201 443",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            21,
            "Bloquear correo inventado",
            validar_respuesta(
                "Que servicios ofrecen?",
                "Soporte tecnico.",
                (
                    "Escribe a "
                    "falso@ejemplo.com"
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            22,
            "Permitir correo autorizado",
            validar_respuesta(
                "Que servicios ofrecen?",
                (
                    "Correo: "
                    "ventas@empresa.com"
                ),
                (
                    "Contacta a "
                    "ventas@empresa.com"
                ),
            ),
            lambda r: contiene(
                r,
                "ventas@empresa.com",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            23,
            "Bloquear URL inventada",
            validar_respuesta(
                "Que servicios ofrecen?",
                "Soporte tecnico.",
                (
                    "Visita "
                    "https://falsa.com/"
                ),
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            24,
            "Permitir URL autorizada",
            validar_respuesta(
                "Que servicios ofrecen?",
                (
                    "Sitio web: "
                    "https://empresa.com/"
                ),
                (
                    "Visita "
                    "https://empresa.com/"
                ),
            ),
            lambda r: contiene(
                r,
                "https://empresa.com/",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            25,
            "Bloquear precio inventado",
            validar_respuesta(
                "Que modelos tienen?",
                "Producto disponible.",
                "Cuesta S/ 999.00.",
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            26,
            "Permitir precio autorizado",
            validar_respuesta(
                "Que modelos tienen?",
                (
                    "Precio: "
                    "S/ 500.00"
                ),
                (
                    "El precio es "
                    "S/ 500.00."
                ),
            ),
            lambda r: contiene(
                r,
                "S/ 500.00",
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            27,
            "Bloquear metodo inventado",
            validar_respuesta(
                "Que servicios ofrecen?",
                (
                    "La empresa ofrece "
                    "soporte tecnico."
                ),
                "Aceptamos Mastercard.",
            ),
            lambda r: (
                r == RESPUESTA_SIN_DATO
            ),
        )
    )

    casos.append(
        ejecutar_caso(
            28,
            "Permitir respuesta normal",
            validar_respuesta(
                "Que servicios ofrecen?",
                (
                    "La empresa ofrece "
                    "soporte tecnico."
                ),
                (
                    "La empresa ofrece "
                    "soporte tecnico."
                ),
            ),
            lambda r: contiene(
                r,
                "soporte tecnico",
            ),
        )
    )

    return casos


def probar_falsos_positivos():
    casos = []

    casos.append(
        ejecutar_caso(
            29,
            "Aceptan devoluciones no es pago",
            resolver_consulta_critica(
                "Aceptan devoluciones?",
                (
                    "La empresa ofrece "
                    "soporte tecnico."
                ),
            ),
            lambda r: r is None,
        )
    )

    casos.append(
        ejecutar_caso(
            30,
            "Soporte disponible no es stock",
            resolver_consulta_critica(
                (
                    "El soporte esta "
                    "disponible?"
                ),
                (
                    "Soporte tecnico "
                    "disponible."
                ),
            ),
            lambda r: r is None,
        )
    )

    return casos


def main():
    print(
        "\nPRUEBAS DEL VALIDADOR"
    )
    print(
        "=" * 50
    )

    resultados = []

    print(
        "\nResolucion de datos criticos\n"
    )

    resultados.extend(
        probar_resolucion_critica()
    )

    print(
        "\nValidacion de salida de IA\n"
    )

    resultados.extend(
        probar_validacion_salida()
    )

    print(
        "\nFalsos positivos\n"
    )

    resultados.extend(
        probar_falsos_positivos()
    )

    total = len(
        resultados
    )

    aprobados = sum(
        resultados
    )

    fallidos = (
        total - aprobados
    )

    porcentaje = (
        aprobados
        / total
        * 100
    )

    print(
        "\n"
        + "=" * 50
    )

    print(
        f"TOTAL: {total}"
    )

    print(
        f"APROBADOS: {aprobados}"
    )

    print(
        f"FALLIDOS: {fallidos}"
    )

    print(
        f"RESULTADO: "
        f"{porcentaje:.2f}%"
    )

    if fallidos == 0:
        print(
            "\nVALIDADOR APROBADO"
        )
    else:
        print(
            "\nVALIDADOR REQUIERE "
            "AJUSTES"
        )


if __name__ == "__main__":
    main()