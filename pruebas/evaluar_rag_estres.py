import json
import math
import sys
from pathlib import Path
from time import perf_counter

RUTA_BASE = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

if str(RUTA_BASE) not in sys.path:
    sys.path.insert(
        0,
        str(RUTA_BASE),
    )


from servicios.rag import consultar_rag

RUTA_REPORTE = (
    RUTA_BASE
    / "datos"
    / "reporte_rag_estres.json"
)


CASOS = []


def agregar_positivo(
    pregunta,
    fuentes_requeridas,
    categoria,
    exigir_todas=False,
):
    CASOS.append(
        {
            "pregunta": pregunta,
            "esperado": True,
            "fuentes_requeridas": (
                fuentes_requeridas
            ),
            "categoria": categoria,
            "exigir_todas": exigir_todas,
        }
    )


def agregar_negativo(
    pregunta,
    categoria,
):
    CASOS.append(
        {
            "pregunta": pregunta,
            "esperado": False,
            "fuentes_requeridas": [],
            "categoria": categoria,
            "exigir_todas": False,
        }
    )


agregar_positivo(
    "¿De qué maneras puedo pagarles?",
    [
        "comercial/formas_pago.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "q metodos d pago tienen?",
    [
        "comercial/formas_pago.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "Si quiero comprar algo, ¿qué tengo que hacer primero?",
    [
        "comercial/proceso_compra.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "cm hago una compra?",
    [
        "comercial/proceso_compra.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "Pásame sus datos para comunicarme",
    [
        "empresa/contacto.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "tienen algun numero o wsp?",
    [
        "empresa/contacto.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Cuál es el giro del negocio?",
    [
        "empresa/identidad.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "¿Qué tipo de negocio son ustedes?",
    [
        "empresa/identidad.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "¿En qué lugar puedo encontrarlos?",
    [
        "empresa/ubicaciones.txt",
        "empresa/contacto.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "dond estan ubicads?",
    [
        "empresa/ubicaciones.txt",
        "empresa/contacto.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Mandarían mi compra a domicilio?",
    [
        "logistica/envios.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "hacen envios o deliverys?",
    [
        "logistica/envios.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Puedo ir personalmente por mi compra?",
    [
        "logistica/recojo.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "puedo recojer mi pedido?",
    [
        "logistica/recojo.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Qué trae el paquete para emprendedores?",
    [
        "planes/emprendedor.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "cuanto esta el plam emprendedro?",
    [
        "planes/emprendedor.txt",
    ],
    "errores",
)

agregar_positivo(
    "Necesito información del paquete para una microempresa",
    [
        "planes/micro_empresa.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "precio plan micro emprsa",
    [
        "planes/micro_empresa.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Qué opción tienen para uso personal?",
    [
        "planes/personal.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "q trae el plan personl?",
    [
        "planes/personal.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Qué respaldo tienen los productos si presentan problemas?",
    [
        "politicas/garantia.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "cuanto tiempo d garantia dan?",
    [
        "politicas/garantia.txt",
        "faq/preguntas_frecuentes.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Qué clase de artículos comercializan?",
    [
        "productos/categorias.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "q productos manejan ustedes?",
    [
        "productos/categorias.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Con qué fabricantes o marcas trabajan?",
    [
        "productos/marcas_y_disponibilidad.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "q marcas manejan?",
    [
        "productos/marcas_y_disponibilidad.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Pueden ayudar a proteger los sistemas de una empresa?",
    [
        "servicios/ciberseguridad.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "tienen cibersegurdad?",
    [
        "servicios/ciberseguridad.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Cuentan con una mesa para atender incidencias técnicas?",
    [
        "servicios/help_desk.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "tienen help desck?",
    [
        "servicios/help_desk.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Dan asistencia relacionada con componentes físicos?",
    [
        "servicios/ingenieria_hardware.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "hacen ingenieria d hardwar?",
    [
        "servicios/ingenieria_hardware.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Pueden recuperar archivos que se perdieron?",
    [
        "servicios/recuperacion_datos.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "recuperan datoss perdidos?",
    [
        "servicios/recuperacion_datos.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Implementan infraestructura de red?",
    [
        "servicios/redes_comunicaciones.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "trabajan cn redes y comunicacion?",
    [
        "servicios/redes_comunicaciones.txt",
    ],
    "errores",
)

agregar_positivo(
    "Mi impresora está fallando, ¿ustedes trabajan con eso?",
    [
        "servicios/reparacion_impresoras.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "reparan inpresoras?",
    [
        "servicios/reparacion_impresoras.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Instalan soluciones de seguridad electrónica?",
    [
        "servicios/seguridad_electronica.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "tienen segurida electronica?",
    [
        "servicios/seguridad_electronica.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Un técnico puede atenderme presencialmente?",
    [
        "servicios/soporte_in_situ.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "tienen soporte presencial in situ?",
    [
        "servicios/soporte_in_situ.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Pueden ayudarme sin ir físicamente a mi local?",
    [
        "servicios/soporte_remoto.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "soporte remotoo tienen?",
    [
        "servicios/soporte_remoto.txt",
    ],
    "errores",
)

agregar_positivo(
    "Necesito asistencia general para los sistemas informáticos",
    [
        "servicios/soporte_ti.txt",
    ],
    "parafrasis",
)

agregar_positivo(
    "dan soport ti?",
    [
        "servicios/soporte_ti.txt",
    ],
    "errores",
)

agregar_positivo(
    "¿Qué formas de pago tienen y cómo hacen los envíos?",
    [
        "comercial/formas_pago.txt",
        "logistica/envios.txt",
    ],
    "multi_intencion",
    exigir_todas=True,
)

agregar_positivo(
    "Quiero saber dónde están y cómo puedo contactarlos",
    [
        "empresa/ubicaciones.txt",
        "empresa/contacto.txt",
    ],
    "multi_intencion",
    exigir_todas=True,
)

agregar_positivo(
    "¿Cómo funciona la garantía y también el envío?",
    [
        "politicas/garantia.txt",
        "logistica/envios.txt",
    ],
    "multi_intencion",
    exigir_todas=True,
)

agregar_positivo(
    "¿Qué productos venden y qué marcas manejan?",
    [
        "productos/categorias.txt",
        "productos/marcas_y_disponibilidad.txt",
    ],
    "multi_intencion",
    exigir_todas=True,
)


agregar_negativo(
    "¿Cuál es la capital de Canadá?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cómo preparo arroz chaufa?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cuánto mide una cancha de vóley?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Qué películas están en cartelera?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cómo funciona una impresora 3D?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Qué significa HTTP?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cómo puedo aprender Java desde cero?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cuánto cuesta Spotify Premium?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Qué temperatura hará mañana en Lima?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cómo saco un pasaporte?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cuántas calorías tiene una manzana?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cómo cambio una llanta de automóvil?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Qué es la fotosíntesis?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Quién escribió Don Quijote?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Cómo calculo interés compuesto?",
    "fuera_dominio",
)

agregar_negativo(
    "¿Qué servicio incluye NOVA-4421?",
    "identificador_inexistente",
)

agregar_negativo(
    "¿Qué incluye el plan ORION-404?",
    "identificador_inexistente",
)

agregar_negativo(
    "¿Cuál es el stock del iPhone 18 hoy?",
    "dato_dinamico",
)

agregar_negativo(
    "¿Dónde está mi pedido 45821?",
    "dato_dinamico",
)

agregar_negativo(
    "¿Cuál es el precio actual de Ethereum?",
    "dato_dinamico",
)


def validar_cantidad():
    total = len(
        CASOS
    )

    if total != 70:
        raise RuntimeError(
            "La prueba de estrés debe "
            f"tener 70 casos y tiene {total}."
        )


def normalizar_fuentes(
    fuentes,
):
    return {
        str(fuente).replace(
            "\\",
            "/",
        )
        for fuente in fuentes
    }


def evaluar_fuentes(
    fuentes,
    requeridas,
    exigir_todas,
):
    if not requeridas:
        return True

    fuentes_set = normalizar_fuentes(
        fuentes
    )

    requeridas_set = normalizar_fuentes(
        requeridas
    )

    if exigir_todas:
        return (
            requeridas_set
            <= fuentes_set
        )

    return bool(
        fuentes_set
        & requeridas_set
    )


def evaluar_top1(
    fuentes,
    requeridas,
):
    if not requeridas:
        return True

    if not fuentes:
        return False

    primera = (
        str(fuentes[0])
        .replace(
            "\\",
            "/",
        )
    )

    return primera in normalizar_fuentes(
        requeridas
    )


def calcular_percentil(
    valores,
    percentil,
):
    if not valores:
        return 0.0

    ordenados = sorted(
        valores
    )

    posicion = math.ceil(
        percentil
        * len(ordenados)
    )

    posicion = max(
        1,
        posicion,
    )

    return ordenados[
        posicion - 1
    ]


def ejecutar_caso(
    numero,
    caso,
):
    pregunta = caso[
        "pregunta"
    ]

    esperado = caso[
        "esperado"
    ]

    requeridas = caso[
        "fuentes_requeridas"
    ]

    exigir_todas = caso[
        "exigir_todas"
    ]

    inicio = perf_counter()

    resultado = consultar_rag(
        pregunta
    )

    tiempo = (
        perf_counter()
        - inicio
    )

    encontrado = bool(
        resultado.get(
            "encontrado",
            False,
        )
    )

    fuentes = resultado.get(
        "fuentes",
        [],
    )

    binario_ok = (
        encontrado
        == esperado
    )

    fuente_ok = True
    top1_ok = True

    if esperado:
        fuente_ok = (
            encontrado
            and evaluar_fuentes(
                fuentes,
                requeridas,
                exigir_todas,
            )
        )

        top1_ok = (
            encontrado
            and evaluar_top1(
                fuentes,
                requeridas,
            )
        )

    estado = (
        "OK"
        if binario_ok
        else "FALLO"
    )

    print(
        f"[{numero:02d}/70] "
        f"{estado} | "
        f"{caso['categoria']} | "
        f"{tiempo:.3f}s"
    )

    print(
        f"    {pregunta}"
    )

    if not binario_ok:
        print(
            "    Esperado:",
            esperado,
        )

        print(
            "    Obtenido:",
            encontrado,
        )

        print(
            "    Fuentes:",
            fuentes,
        )

    elif (
        esperado
        and not fuente_ok
    ):
        print(
            "    FUENTE INCORRECTA"
        )

        print(
            "    Obtenidas:",
            fuentes,
        )

        print(
            "    Requeridas:",
            requeridas,
        )

    elif (
        esperado
        and not top1_ok
    ):
        print(
            "    TOP 1 INCORRECTO"
        )

        print(
            "    Obtenidas:",
            fuentes,
        )

        print(
            "    Esperadas:",
            requeridas,
        )

    return {
        "numero": numero,
        "pregunta": pregunta,
        "categoria": caso[
            "categoria"
        ],
        "esperado": esperado,
        "encontrado": encontrado,
        "binario_ok": binario_ok,
        "fuente_ok": fuente_ok,
        "top1_ok": top1_ok,
        "exigir_todas": exigir_todas,
        "fuentes": fuentes,
        "fuentes_requeridas": requeridas,
        "tiempo_segundos": tiempo,
    }


def calcular_metricas(
    resultados,
):
    tp = 0
    tn = 0
    fp = 0
    fn = 0

    positivos = 0
    fuente_correcta = 0
    top1_correcto = 0

    tiempos = []

    for resultado in resultados:
        esperado = resultado[
            "esperado"
        ]

        encontrado = resultado[
            "encontrado"
        ]

        tiempos.append(
            resultado[
                "tiempo_segundos"
            ]
        )

        if esperado:
            positivos += 1

            if resultado[
                "fuente_ok"
            ]:
                fuente_correcta += 1

            if resultado[
                "top1_ok"
            ]:
                top1_correcto += 1

        if esperado and encontrado:
            tp += 1

        elif (
            not esperado
            and not encontrado
        ):
            tn += 1

        elif (
            not esperado
            and encontrado
        ):
            fp += 1

        elif (
            esperado
            and not encontrado
        ):
            fn += 1

    total = len(
        resultados
    )

    exactitud = (
        (tp + tn)
        / total
        if total
        else 0.0
    )

    precision = (
        tp
        / (tp + fp)
        if (tp + fp)
        else 0.0
    )

    recall = (
        tp
        / (tp + fn)
        if (tp + fn)
        else 0.0
    )

    especificidad = (
        tn
        / (tn + fp)
        if (tn + fp)
        else 0.0
    )

    cobertura_fuentes = (
        fuente_correcta
        / positivos
        if positivos
        else 0.0
    )

    top1 = (
        top1_correcto
        / positivos
        if positivos
        else 0.0
    )

    promedio = (
        sum(tiempos)
        / len(tiempos)
        if tiempos
        else 0.0
    )

    return {
        "total": total,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "exactitud": exactitud,
        "precision": precision,
        "recall": recall,
        "especificidad": especificidad,
        "fuente_correcta": cobertura_fuentes,
        "fuente_top1": top1,
        "tiempo_promedio": promedio,
        "tiempo_p95": calcular_percentil(
            tiempos,
            0.95,
        ),
        "tiempo_minimo": min(
            tiempos,
            default=0.0,
        ),
        "tiempo_maximo": max(
            tiempos,
            default=0.0,
        ),
    }


def calcular_por_categoria(
    resultados,
):
    categorias = {}

    for resultado in resultados:
        categoria = resultado[
            "categoria"
        ]

        if categoria not in categorias:
            categorias[
                categoria
            ] = {
                "total": 0,
                "binario_ok": 0,
                "fuente_ok": 0,
            }

        item = categorias[
            categoria
        ]

        item["total"] += 1

        if resultado[
            "binario_ok"
        ]:
            item[
                "binario_ok"
            ] += 1

        if resultado[
            "fuente_ok"
        ]:
            item[
                "fuente_ok"
            ] += 1

    for item in categorias.values():
        total = item[
            "total"
        ]

        item[
            "exactitud_binaria"
        ] = (
            item[
                "binario_ok"
            ]
            / total
        )

        item[
            "exactitud_fuente"
        ] = (
            item[
                "fuente_ok"
            ]
            / total
        )

    return categorias


def mostrar_resumen(
    metricas,
    categorias,
):
    print()
    print(
        "=" * 72
    )

    print(
        "RESULTADOS - PRUEBA DE ESTRÉS DEL RAG"
    )

    print(
        "=" * 72
    )

    print()
    print(
        "Total:",
        metricas["total"],
    )

    print(
        "TP:",
        metricas["tp"],
    )

    print(
        "TN:",
        metricas["tn"],
    )

    print(
        "FP:",
        metricas["fp"],
    )

    print(
        "FN:",
        metricas["fn"],
    )

    print()
    print(
        "Exactitud:",
        f"{metricas['exactitud'] * 100:.2f}%",
    )

    print(
        "Precisión:",
        f"{metricas['precision'] * 100:.2f}%",
    )

    print(
        "Recall:",
        f"{metricas['recall'] * 100:.2f}%",
    )

    print(
        "Especificidad:",
        f"{metricas['especificidad'] * 100:.2f}%",
    )

    print()
    print(
        "Fuente correcta:",
        f"{metricas['fuente_correcta'] * 100:.2f}%",
    )

    print(
        "Fuente Top 1:",
        f"{metricas['fuente_top1'] * 100:.2f}%",
    )

    print()
    print(
        "Tiempo promedio:",
        f"{metricas['tiempo_promedio']:.3f}s",
    )

    print(
        "Tiempo P95:",
        f"{metricas['tiempo_p95']:.3f}s",
    )

    print(
        "Tiempo máximo:",
        f"{metricas['tiempo_maximo']:.3f}s",
    )

    print()
    print(
        "RESULTADOS POR TIPO DE PRUEBA"
    )

    for nombre, datos in sorted(
        categorias.items()
    ):
        print()
        print(
            nombre
        )

        print(
            "  Casos:",
            datos["total"],
        )

        print(
            "  Binario:",
            (
                f"{datos['exactitud_binaria'] * 100:.2f}%"
            ),
        )

        print(
            "  Fuente:",
            (
                f"{datos['exactitud_fuente'] * 100:.2f}%"
            ),
        )


def guardar_reporte(
    metricas,
    categorias,
    resultados,
):
    RUTA_REPORTE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    reporte = {
        "metricas": metricas,
        "por_categoria": categorias,
        "resultados": resultados,
    }

    RUTA_REPORTE.write_text(
        json.dumps(
            reporte,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print()
    print(
        "Reporte guardado en:"
    )

    print(
        RUTA_REPORTE
    )


def ejecutar():
    validar_cantidad()

    print()
    print(
        "=" * 72
    )

    print(
        "PRUEBA DE ESTRÉS DEL RAG REAL"
    )

    print(
        "=" * 72
    )

    positivos = sum(
        1
        for caso in CASOS
        if caso["esperado"]
    )

    negativos = (
        len(CASOS)
        - positivos
    )

    print()
    print(
        "Casos:",
        len(CASOS),
    )

    print(
        "Positivos:",
        positivos,
    )

    print(
        "Negativos:",
        negativos,
    )

    print()
    print(
        "Calentando modelo..."
    )

    inicio = perf_counter()

    consultar_rag(
        "formas de pago"
    )

    tiempo = (
        perf_counter()
        - inicio
    )

    print(
        f"RAG preparado en {tiempo:.3f}s."
    )

    print()
    print(
        "Iniciando prueba..."
    )

    print()

    resultados = []

    for numero, caso in enumerate(
        CASOS,
        start=1,
    ):
        resultado = ejecutar_caso(
            numero,
            caso,
        )

        resultados.append(
            resultado
        )

    metricas = calcular_metricas(
        resultados
    )

    categorias = (
        calcular_por_categoria(
            resultados
        )
    )

    mostrar_resumen(
        metricas,
        categorias,
    )

    guardar_reporte(
        metricas,
        categorias,
        resultados,
    )


if __name__ == "__main__":
    ejecutar()