import json
import math
import os
import sys
import tempfile
from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path
from time import perf_counter
from uuid import uuid4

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


RUTA_DATOS = RUTA_BASE / "datos"

# Esta evaluación NO importa servicios.rag, porque ese módulo permite
# recurrir al RAG temporal. Se importa el módulo real al ejecutar.


CASOS = []


def agregar_positivos(
    consultas,
    fuentes_validas,
):
    for consulta in consultas:
        CASOS.append(
            {
                "pregunta": consulta,
                "esperado": True,
                "fuentes_validas": (
                    fuentes_validas
                ),
            }
        )


def agregar_negativo(
    consulta,
):
    CASOS.append(
        {
            "pregunta": consulta,
            "esperado": False,
            "fuentes_validas": [],
        }
    )


agregar_positivos(
    [
        "¿Qué formas de pago aceptan?",
        "¿Puedo pagar con tarjeta?",
        "¿Aceptan transferencias?",
        "¿Con qué bancos puedo pagar?",
    ],
    [
        "comercial/formas_pago.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿Cómo realizo una compra?",
        "¿Cuál es el proceso para comprar?",
        "Quiero comprar un producto, ¿qué pasos sigo?",
        "¿Cómo funciona el proceso de compra?",
    ],
    [
        "comercial/proceso_compra.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿Cómo puedo contactarlos?",
        "¿Cuál es su número de contacto?",
        "¿Tienen WhatsApp?",
        "¿Qué medios de contacto tienen?",
    ],
    [
        "empresa/contacto.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿A qué se dedica la empresa?",
        "¿Qué hace la empresa?",
        "¿Cuál es la actividad de la empresa?",
    ],
    [
        "empresa/identidad.txt",
    ],
)

agregar_positivos(
    [
        "¿Dónde están ubicados?",
        "¿Cuál es la ubicación de la empresa?",
        "¿Tienen local físico?",
    ],
    [
        "empresa/ubicaciones.txt",
        "empresa/contacto.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿Realizan envíos?",
        "¿Cómo funcionan los envíos?",
        "¿Hacen delivery?",
        "¿Cómo entregan los pedidos?",
    ],
    [
        "logistica/envios.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿Puedo recoger mi pedido?",
        "¿Tienen recojo?",
        "¿Cómo funciona el recojo de productos?",
    ],
    [
        "logistica/recojo.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿Qué incluye el plan emprendedor?",
        "precio del plan emprendedor",
        "¿Cuánto cuesta el plan emprendedor?",
        "Háblame del plan para emprendedores",
    ],
    [
        "planes/emprendedor.txt",
    ],
)

agregar_positivos(
    [
        "¿Qué incluye el plan micro empresa?",
        "precio del plan micro empresa",
        "¿Cuánto cuesta el plan para micro empresa?",
        "Háblame del plan de micro empresa",
    ],
    [
        "planes/micro_empresa.txt",
    ],
)

agregar_positivos(
    [
        "¿Qué incluye el plan personal?",
        "precio del plan personal",
        "¿Cuánto cuesta el plan personal?",
        "Háblame del plan personal",
    ],
    [
        "planes/personal.txt",
    ],
)

agregar_positivos(
    [
        "¿Cuánto dura la garantía?",
        "¿Qué cubre la garantía?",
        "¿Tienen garantía?",
        "Explícame la política de garantía",
        "¿Cómo funciona la garantía de los productos?",
    ],
    [
        "politicas/garantia.txt",
        "faq/preguntas_frecuentes.txt",
    ],
)

agregar_positivos(
    [
        "¿Qué categorías de productos venden?",
        "¿Qué tipos de productos comercializan?",
        "¿Qué productos manejan?",
        "¿Qué categorías tienen disponibles?",
    ],
    [
        "productos/categorias.txt",
    ],
)

agregar_positivos(
    [
        "¿Qué marcas manejan?",
        "¿Trabajan con distintas marcas?",
        "¿Qué marcas tienen disponibles?",
        "¿Cómo sé qué marcas están disponibles?",
    ],
    [
        "productos/marcas_y_disponibilidad.txt",
    ],
)

agregar_positivos(
    [
        "¿Ofrecen ciberseguridad?",
        "¿Tienen servicio de ciberseguridad?",
        "¿Qué incluye ciberseguridad?",
    ],
    [
        "servicios/ciberseguridad.txt",
    ],
)

agregar_positivos(
    [
        "¿Ofrecen help desk?",
        "¿Tienen mesa de ayuda?",
        "¿Qué incluye el servicio help desk?",
    ],
    [
        "servicios/help_desk.txt",
    ],
)

agregar_positivos(
    [
        "¿Ofrecen ingeniería de hardware?",
        "¿Trabajan con hardware?",
        "¿Qué incluye ingeniería de hardware?",
    ],
    [
        "servicios/ingenieria_hardware.txt",
    ],
)

agregar_positivos(
    [
        "¿Recuperan datos?",
        "¿Tienen recuperación de datos?",
        "¿Qué incluye el servicio de recuperación de datos?",
    ],
    [
        "servicios/recuperacion_datos.txt",
    ],
)

agregar_positivos(
    [
        "¿Ofrecen redes y comunicaciones?",
        "¿Trabajan con redes?",
        "¿Qué incluye redes y comunicaciones?",
    ],
    [
        "servicios/redes_comunicaciones.txt",
    ],
)

agregar_positivos(
    [
        "¿Reparan impresoras?",
        "¿Tienen servicio de reparación de impresoras?",
        "¿Qué incluye reparación de impresoras?",
    ],
    [
        "servicios/reparacion_impresoras.txt",
    ],
)

agregar_positivos(
    [
        "¿Ofrecen seguridad electrónica?",
        "¿Tienen servicio de seguridad electrónica?",
        "¿Qué incluye seguridad electrónica?",
    ],
    [
        "servicios/seguridad_electronica.txt",
    ],
)

agregar_positivos(
    [
        "¿Tienen soporte in situ?",
    ],
    [
        "servicios/soporte_in_situ.txt",
    ],
)

agregar_positivos(
    [
        "¿Tienen soporte remoto?",
    ],
    [
        "servicios/soporte_remoto.txt",
    ],
)

agregar_positivos(
    [
        "¿Ofrecen soporte TI?",
        "¿Qué incluye el soporte TI?",
    ],
    [
        "servicios/soporte_ti.txt",
    ],
)


NEGATIVOS = [
    "¿Qué es el servicio OMEGA-731?",
    "¿Qué incluye el servicio ZETA-884?",
    "¿Qué incluye el servicio ALFA-271?",
    "¿Qué motor usa una motocicleta deportiva?",
    "¿Cómo preparo una lasaña?",
    "¿Quién ganó el último mundial de fútbol?",
    "¿Cuál será el clima mañana?",
    "¿Para qué sirve la aspirina?",
    "¿Cómo funciona un decorador de Python?",
    "¿Qué alimento debe comer un perro?",
    "¿Cuánto cuesta un vuelo a Japón?",
    "¿Qué series hay en Netflix?",
    "¿Cuál es el precio actual de Bitcoin?",
    "¿Cómo aprender a tocar piano?",
    "¿Cómo resuelvo una ecuación cuadrática?",
    "¿Quién fue presidente del Perú en 1990?",
    "¿Cuánto demora un viaje a Marte?",
    "¿Cómo crear una cuenta de TikTok?",
    "¿Qué rutina debo hacer en el gimnasio?",
    "¿Cómo reservar un hotel en Cusco?",
    "¿Cuál es el tipo de cambio del dólar hoy?",
    "¿Qué aceite usa un automóvil deportivo?",
    "¿Cuáles son los acordes de una guitarra?",
    "¿Cómo se juega ajedrez?",
    "¿Cómo postulo a una universidad?",
]


for pregunta in NEGATIVOS:
    agregar_negativo(
        pregunta
    )


if len(CASOS) != 100:
    raise RuntimeError(
        "La batería debe contener "
        f"100 casos, pero contiene "
        f"{len(CASOS)}."
    )


def comprobar_indice_real(modulo_rag):
    """Comprueba que la colección real contiene las fuentes evaluadas.

    No reconstruye ChromaDB, no sincroniza documentos ni modifica el índice.
    """
    coleccion = modulo_rag.obtener_coleccion()
    if coleccion is None:
        raise RuntimeError(
            "No hay una colección real activa. "
            "No se ejecutarán las 100 consultas ni se usará el RAG temporal. "
            "Comprueba primero el estado de ChromaDB."
        )

    total_chunks = coleccion.count()
    if total_chunks <= 0:
        raise RuntimeError(
            "La colección real está vacía. "
            "Se cancela la evaluación sin reconstruir la base."
        )

    fuentes_indexadas = set()
    tamano_lote = 500
    for desplazamiento in range(0, total_chunks, tamano_lote):
        registros = coleccion.get(
            include=["metadatas"],
            limit=tamano_lote,
            offset=desplazamiento,
        )
        for metadata in registros.get("metadatas") or []:
            if isinstance(metadata, dict):
                fuente = metadata.get("source")
                if isinstance(fuente, str) and fuente:
                    fuentes_indexadas.add(fuente.replace("\\", "/"))

    sin_cobertura = [
        caso["pregunta"]
        for caso in CASOS
        if caso["esperado"]
        and not any(
            fuente in fuentes_indexadas
            for fuente in caso["fuentes_validas"]
        )
    ]
    if sin_cobertura:
        muestras = "\n".join(
            f"- {pregunta}" for pregunta in sin_cobertura[:8]
        )
        raise RuntimeError(
            f"La colección no cubre {len(sin_cobertura)} de las "
            "preguntas positivas de esta batería. "
            "Puede que falten documentos o que la batería esté desactualizada.\n"
            f"Ejemplos:\n{muestras}\n"
            "No se realizaron las 100 consultas ni se modificó la base."
        )

    print(
        f"Colección real: {coleccion.name} | "
        f"Chunks: {total_chunks} | "
        f"Fuentes distintas: {len(fuentes_indexadas)}"
    )
    return {
        "coleccion": coleccion.name,
        "chunks": total_chunks,
        "fuentes_indexadas": len(fuentes_indexadas),
    }


def fuente_correcta(
    fuentes,
    fuentes_validas,
):
    if not fuentes_validas:
        return True

    for fuente in fuentes:
        if fuente in fuentes_validas:
            return True

    return False


def top_1_correcto(
    fuentes,
    fuentes_validas,
):
    if not fuentes_validas:
        return True

    if not fuentes:
        return False

    return (
        fuentes[0]
        in fuentes_validas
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


def ejecutar_prueba(
    numero,
    caso,
    consultar,
):
    pregunta = caso[
        "pregunta"
    ]

    esperado = caso[
        "esperado"
    ]

    fuentes_validas = caso[
        "fuentes_validas"
    ]

    inicio = perf_counter()

    resultado = consultar(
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
            and fuente_correcta(
                fuentes,
                fuentes_validas,
            )
        )

        top1_ok = (
            encontrado
            and top_1_correcto(
                fuentes,
                fuentes_validas,
            )
        )

    estado = (
        "OK"
        if binario_ok
        else "FALLO"
    )

    print(
        f"[{numero:03d}/100] "
        f"{estado} | "
        f"{tiempo:.3f}s | "
        f"{pregunta}"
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
            "    ADVERTENCIA DE RANKING"
        )

        print(
            "    Fuentes obtenidas:",
            fuentes,
        )

        print(
            "    Fuentes esperadas:",
            fuentes_validas,
        )

    return {
        "numero": numero,
        "pregunta": pregunta,
        "esperado": esperado,
        "encontrado": encontrado,
        "binario_ok": binario_ok,
        "fuente_ok": fuente_ok,
        "top1_ok": top1_ok,
        "fuentes": fuentes,
        "fuentes_validas": fuentes_validas,
        "tiempo_segundos": tiempo,
    }


def mostrar_resumen(
    resultados,
):
    tp = 0
    tn = 0
    fp = 0
    fn = 0

    aciertos_fuente = 0
    aciertos_top1 = 0
    positivos = 0

    tiempos = []

    for item in resultados:
        esperado = item[
            "esperado"
        ]

        encontrado = item[
            "encontrado"
        ]

        tiempos.append(
            item[
                "tiempo_segundos"
            ]
        )

        if esperado:
            positivos += 1

            if item[
                "fuente_ok"
            ]:
                aciertos_fuente += 1

            if item[
                "top1_ok"
            ]:
                aciertos_top1 += 1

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

    ranking = (
        aciertos_fuente
        / positivos
        if positivos
        else 0.0
    )

    top1 = (
        aciertos_top1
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

    p95 = calcular_percentil(
        tiempos,
        0.95,
    )

    maximo = max(
        tiempos,
        default=0.0,
    )

    minimo = min(
        tiempos,
        default=0.0,
    )

    print()
    print(
        "=" * 70
    )

    print(
        "RESULTADOS DE LA BATERÍA RAG - 100 CASOS"
    )

    print(
        "=" * 70
    )

    print()
    print(
        "Total:",
        total,
    )

    print(
        "TP:",
        tp,
    )

    print(
        "TN:",
        tn,
    )

    print(
        "FP:",
        fp,
    )

    print(
        "FN:",
        fn,
    )

    print()
    print(
        f"Exactitud binaria: "
        f"{exactitud * 100:.2f}%"
    )

    print(
        f"Precisión: "
        f"{precision * 100:.2f}%"
    )

    print(
        f"Recall: "
        f"{recall * 100:.2f}%"
    )

    print(
        f"Especificidad: "
        f"{especificidad * 100:.2f}%"
    )

    print()
    print(
        f"Fuente correcta: "
        f"{ranking * 100:.2f}%"
    )

    print(
        f"Fuente correcta en Top 1: "
        f"{top1 * 100:.2f}%"
    )

    print()
    print(
        f"Tiempo promedio: "
        f"{promedio:.3f}s"
    )

    print(
        f"Tiempo P95: "
        f"{p95:.3f}s"
    )

    print(
        f"Tiempo mínimo: "
        f"{minimo:.3f}s"
    )

    print(
        f"Tiempo máximo: "
        f"{maximo:.3f}s"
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
        "fuente_correcta": ranking,
        "fuente_top1": top1,
        "tiempo_promedio": promedio,
        "tiempo_p95": p95,
        "tiempo_minimo": minimo,
        "tiempo_maximo": maximo,
    }


def guardar_reporte(metricas, resultados, informacion_indice):
    """Guarda un reporte nuevo sin sobrescribir evaluaciones anteriores."""
    RUTA_DATOS.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now(UTC)
    nombre = (
        f"reporte_rag_100_{fecha.strftime('%Y%m%dT%H%M%S%fZ')}_"
        f"{uuid4().hex[:8]}.json"
    )
    ruta_reporte = RUTA_DATOS / nombre

    reporte = {
        "fecha_utc": fecha.isoformat(timespec="seconds"),
        "indice_real": informacion_indice,
        "metricas": metricas,
        "resultados": resultados,
    }

    ruta_temporal = None
    try:
        descriptor, nombre_temporal = tempfile.mkstemp(
            prefix=".reporte_rag_100_",
            suffix=".tmp",
            dir=RUTA_DATOS,
        )
        ruta_temporal = Path(nombre_temporal)
        with os.fdopen(
            descriptor, "w", encoding="utf-8", newline="\n"
        ) as archivo:
            json.dump(reporte, archivo, ensure_ascii=False, indent=2)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(ruta_temporal, ruta_reporte)
    finally:
        if ruta_temporal is not None:
            ruta_temporal.unlink(missing_ok=True)

    print(f"\nReporte nuevo guardado en: {ruta_reporte}")
    return ruta_reporte


def ejecutar():
    print()
    print(
        "=" * 70
    )

    print(
        "EVALUACIÓN DEL RAG REAL"
    )

    print(
        "=" * 70
    )

    print()
    print(
        "Casos:",
        len(CASOS),
    )

    print(
        "Positivos:",
        sum(
            1
            for caso in CASOS
            if caso["esperado"]
        ),
    )

    print(
        "Negativos:",
        sum(
            1
            for caso in CASOS
            if not caso["esperado"]
        ),
    )

    # Importación diferida para evitar la alternativa de RAG temporal.
    modulo_rag = import_module("servicios.rag_real")
    informacion_indice = comprobar_indice_real(modulo_rag)
    consultar = modulo_rag.consultar_rag

    print()
    print(
        "Realizando consulta de calentamiento..."
    )

    inicio = perf_counter()

    consultar(
        "precio del plan emprendedor"
    )

    tiempo_carga = (
        perf_counter()
        - inicio
    )

    print(
        f"RAG preparado en "
        f"{tiempo_carga:.3f}s."
    )

    print()
    print(
        "Iniciando las 100 pruebas..."
    )

    print()

    resultados = []

    for numero, caso in enumerate(
        CASOS,
        start=1,
    ):
        resultado = ejecutar_prueba(
            numero,
            caso,
            consultar,
        )

        resultados.append(
            resultado
        )

    metricas = mostrar_resumen(
        resultados
    )

    guardar_reporte(
        metricas,
        resultados,
        informacion_indice,
    )


if __name__ == "__main__":
    ejecutar()