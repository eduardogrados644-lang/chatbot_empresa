r"""Diagnostica ocho consultas del RAG real sin modificar el proyecto.

Copia el código imprescindible, el manifiesto y ChromaDB a una carpeta
pasajera. Las consultas se ejecutan en otro proceso contra esa COPIA.
Solo escribe un reporte JSON nuevo en datos/ del proyecto original.

Ejecutar desde la carpeta principal del proyecto:
    .venv\Scripts\python.exe pruebas\diagnosticar_ranking_rag.py
"""

import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_REPORTE = RUTA_PROYECTO / "datos"
ARCHIVOS_CODIGO = (
    "servicios/rag_real.py",
    "servicios/versionado_rag.py",
)
CASOS = (
    (7, "Quiero comprar un producto, ¿qué pasos sigo?", "compra", (
        "comercial/proceso_compra.txt", "faq/preguntas_frecuentes.txt",
    )),
    (14, "¿Qué hace la empresa?", "identidad", (
        "empresa/identidad.txt",
    )),
    (23, "¿Puedo recoger mi pedido?", "recojo", (
        "logistica/recojo.txt", "faq/preguntas_frecuentes.txt",
    )),
    (24, "¿Tienen recojo?", "recojo", (
        "logistica/recojo.txt", "faq/preguntas_frecuentes.txt",
    )),
    (25, "¿Cómo funciona el recojo de productos?", "recojo", (
        "logistica/recojo.txt", "faq/preguntas_frecuentes.txt",
    )),
    (70, "¿Tienen servicio de seguridad electrónica?", "seguridad_electronica", (
        "servicios/seguridad_electronica.txt",
    )),
    (72, "¿Tienen soporte in situ?", "soporte_in_situ", (
        "servicios/soporte_in_situ.txt",
    )),
    (73, "¿Tienen soporte remoto?", "soporte_remoto", (
        "servicios/soporte_remoto.txt",
    )),
)


def preparar_copia(raiz):
    """Aísla todos los accesos de ChromaDB del proyecto real."""
    origen_db = RUTA_PROYECTO / "chroma_db"
    if not origen_db.is_dir():
        raise FileNotFoundError("No existe chroma_db/ en el proyecto.")

    for nombre in ARCHIVOS_CODIGO:
        origen = RUTA_PROYECTO / nombre
        if not origen.is_file():
            raise FileNotFoundError(f"Falta el módulo {nombre}.")
        destino = raiz / nombre
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)

    shutil.copytree(origen_db, raiz / "chroma_db")
    (raiz / "datos").mkdir(parents=True, exist_ok=True)
    manifiesto = RUTA_PROYECTO / "datos" / "rag_activo.json"
    if manifiesto.exists():
        shutil.copy2(manifiesto, raiz / "datos" / "rag_activo.json")

    archivo = raiz / "pruebas" / "diagnosticar_ranking_rag.py"
    archivo.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__).resolve(), archivo)
    return archivo


def fuentes_de_resultados(candidatos):
    """Fuentes únicas, con el mismo orden que construir_respuesta del RAG."""
    return list(dict.fromkeys(
        str(candidato["fuente"]) for candidato in candidatos
    ))


def evaluar_fuentes(fuentes, esperadas):
    return {
        "fuente_valida": bool(set(fuentes).intersection(esperadas)),
        "top1_valido": bool(fuentes and fuentes[0] in esperadas),
    }


def puntuar_candidato(rag, consulta, tema, objetos,
                      identificadores, documento, metadata, distancia):
    """Repite filtros y cálculo reales; no altera constantes del RAG."""
    texto_candidato = rag.construir_texto_candidato(documento, metadata)
    if identificadores and not rag.candidato_contiene_identificador(
        identificadores, texto_candidato
    ):
        return None, "identificador_no_coincide"
    if distancia > rag.DISTANCIA_MAXIMA_SEGURIDAD and not identificadores:
        return None, "distancia_fuera_de_limite"

    categoria = rag.obtener_categoria_metadata(metadata)
    topic = rag.obtener_tema_metadata(metadata)
    texto_objeto = (
        f"{categoria}\n{topic}\n{metadata.get('section', '')}\n{documento}"
    )
    if objetos and not rag.objeto_presente(objetos, texto_objeto):
        return None, "objeto_no_coincide"

    semantico = rag.calcular_puntaje_semantico(distancia)
    texto_lexico = (
        f"{metadata.get('section', '')}\n{categoria}\n{topic}\n{documento}"
    )
    lexico = rag.calcular_puntaje_lexico(consulta, texto_lexico)
    bono_categoria = rag.calcular_ajuste_categoria(tema, metadata)
    bono_topic = rag.calcular_ajuste_topic(consulta, metadata)
    bono_objeto = rag.calcular_ajuste_objeto_topic(objetos, metadata)
    ids_consulta = rag.extraer_identificadores(consulta)
    bono_id = 0.0
    if ids_consulta and rag.candidato_contiene_identificador(
        ids_consulta, texto_candidato
    ):
        bono_id = rag.BONIFICACION_IDENTIFICADOR
    penalizacion = (
        rag.PENALIZACION_REGLA
        if metadata.get("content_role") == "regla" else 0.0
    )
    puntaje = rag.calcular_puntaje_hibrido(
        consulta, documento, metadata, distancia, tema, objetos
    )

    return {
        "fuente": str(metadata.get("source", "desconocido")),
        "categoria": categoria,
        "tema_documento": topic,
        "rol": str(metadata.get("content_role", "")),
        "distancia": round(float(distancia), 6),
        "semantico": round(float(semantico), 6),
        "lexico": round(float(lexico), 6),
        "bono_categoria": round(float(bono_categoria), 6),
        "bono_topic": round(float(bono_topic), 6),
        "bono_objeto": round(float(bono_objeto), 6),
        "bono_identificador": round(float(bono_id), 6),
        "penalizacion": round(float(penalizacion), 6),
        "puntaje": round(float(puntaje), 6),
        "_puntaje_original": puntaje,
        "_metadata": metadata,
        "_documento": documento,
    }, None


def diagnosticar_variante(rag, coleccion, pregunta, tema, modo):
    """Replica consulta_simple con consultas alternativas solo para diagnóstico."""
    consulta = pregunta if modo == "sin_expansion" else rag.expandir_consulta(
        pregunta, tema
    )
    cantidad = min(rag.CANDIDATOS_INICIALES, coleccion.count())
    if cantidad <= 0:
        raise RuntimeError("La colección activa no contiene chunks.")
    resultados = coleccion.query(
        query_texts=[consulta], n_results=cantidad,
        include=["documents", "metadatas", "distances"],
    )
    documentos = resultados.get("documents", [[]])[0]
    metadatos = resultados.get("metadatas", [[]])[0]
    distancias = resultados.get("distances", [[]])[0]
    objetos = rag.obtener_objetos_especificos(pregunta, tema)
    identificadores = rag.extraer_identificadores(pregunta)
    candidatos = []
    descartes = {}
    fuentes_descartadas = []

    for documento, metadata, distancia in zip(
        documentos, metadatos, distancias
    ):
        puntuado, motivo = puntuar_candidato(
            rag, consulta, tema, objetos, identificadores,
            documento, metadata, distancia,
        )
        if motivo is not None:
            descartes[motivo] = descartes.get(motivo, 0) + 1
            fuentes_descartadas.append({
                "fuente": str(metadata.get("source", "desconocido")),
                "motivo": motivo,
                "distancia": round(float(distancia), 6),
            })
            continue
        candidatos.append(puntuado)

    # El tema de contacto usa un filtro adicional en el RAG original.
    if tema == "contacto":
        subtema = rag.detectar_subtema_contacto(pregunta)
        if subtema is not None:
            filtrados = [item for item in candidatos if
                rag.candidato_corresponde_subtema_contacto(
                    item["_documento"], item["_metadata"], subtema
                )
            ]
            if filtrados:
                candidatos = filtrados

    candidatos.sort(
        key=lambda item: (
            item["rol"] != "regla", item["_puntaje_original"]
        ),
        reverse=True,
    )
    minimo = (
        rag.PUNTAJE_MINIMO_SIN_TEMA if tema is None
        else rag.PUNTAJE_MINIMO
    )
    aceptados = [
        item for item in candidatos if item["_puntaje_original"] >= minimo
    ]
    total_superan_umbral = len(aceptados)
    # Equivale al filtrado de secundarios en rag_real.py.
    if aceptados:
        mejor = aceptados[0]["_puntaje_original"]
        if mejor > 0:
            aceptados = [aceptados[0]] + [
                item for item in aceptados[1:]
                if item["_puntaje_original"] >= (
                    mejor * rag.RELACION_MINIMA_RESULTADO_SECUNDARIO
                )
            ]
    finales = aceptados[:rag.MAX_RESULTADOS_FINALES]
    fuentes = fuentes_de_resultados(finales)

    # El reporte no incluye el texto empresarial de los documentos.
    def serializable(item):
        return {clave: valor for clave, valor in item.items()
                if not clave.startswith("_")}

    return {
        "modo": modo,
        "tema": tema,
        "consulta_enviada": consulta,
        "candidatos_chromadb": len(documentos),
        "descartados": descartes,
        "fuentes_descartadas": fuentes_descartadas,
        "umbral": minimo,
        "candidatos_sobre_umbral": total_superan_umbral,
        "candidatos_tras_filtro_relativo": len(aceptados),
        "ranking_filtrado": [serializable(item) for item in candidatos[:12]],
        "fuentes_finales": fuentes,
    }


def diagnosticar_casos(rag):
    coleccion = rag.obtener_coleccion()
    if coleccion is None or coleccion.count() <= 0:
        raise RuntimeError("La colección del RAG real no está disponible o está vacía.")

    datos = []
    for numero, pregunta, tema_sugerido, fuentes_validas in CASOS:
        temas = rag.detectar_temas(pregunta)
        if rag.es_multi_intencion(pregunta, temas):
            raise RuntimeError(
                f"El caso {numero} es multi-intención y requiere otro análisis."
            )
        tema = temas[0] if temas else None
        resultado_real = rag.consultar_rag(pregunta)
        fuentes_reales = resultado_real.get("fuentes", [])
        variantes = [
            diagnosticar_variante(rag, coleccion, pregunta, tema, "original"),
            diagnosticar_variante(rag, coleccion, pregunta, tema, "sin_expansion"),
        ]
        if tema_sugerido != tema:
            variantes.append(diagnosticar_variante(
                rag, coleccion, pregunta, tema_sugerido, "tema_sugerido"
            ))

        # Verifica que el diagnóstico replique las fuentes reales.
        if fuentes_reales != variantes[0]["fuentes_finales"]:
            raise AssertionError(
                f"La reproducción del ranking difiere en el caso {numero}: "
                f"real={fuentes_reales}, diagnostico="
                f"{variantes[0]['fuentes_finales']}. No se publica reporte."
            )
        for variante in variantes:
            variante.update(evaluar_fuentes(
                variante["fuentes_finales"], fuentes_validas
            ))
        datos.append({
            "numero": numero,
            "pregunta": pregunta,
            "tema_detectado": tema,
            "temas_detectados": temas,
            "tema_sugerido_para_diagnostico": tema_sugerido,
            "fuentes_validas": list(fuentes_validas),
            "variantes": variantes,
        })
        print(
            f"[{numero:03d}] tema={tema or 'ninguno'} "
            f"| real={fuentes_reales} | sin_expansion="
            f"{variantes[1]['fuentes_finales']}"
        )
        if len(variantes) == 3:
            print(f"      tema_sugerido={variantes[2]['fuentes_finales']}")

    return {
        "fecha_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "coleccion": coleccion.name,
        "chunks": coleccion.count(),
        "casos": datos,
    }


def guardar_reporte(reporte, carpeta=RUTA_REPORTE):
    """Publica un reporte con nombre único y escritura atómica."""
    carpeta.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    ruta = carpeta / f"diagnostico_ranking_rag_{fecha}_{uuid4().hex[:8]}.json"
    temporal = carpeta / f".diagnostico_rag_{uuid4().hex}.tmp"
    try:
        with temporal.open("x", encoding="utf-8", newline="\n") as archivo:
            json.dump(reporte, archivo, ensure_ascii=False, indent=2)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        temporal.unlink(missing_ok=True)
    return ruta


def ejecutar_diagnostico():
    print("Preparando copia aislada de ChromaDB para el diagnóstico...")
    with tempfile.TemporaryDirectory(prefix="diagnostico_rag_") as temporal:
        raiz = Path(temporal) / "chatbot"
        worker = preparar_copia(raiz)
        ejecucion = subprocess.run(
            [sys.executable, str(worker), "--worker"],
            cwd=str(raiz), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=600,
            check=False,
        )
        if ejecucion.stdout:
            print(ejecucion.stdout, end="")
        if ejecucion.returncode != 0:
            raise RuntimeError(
                "El diagnóstico aislado falló. No se escribió ningún "
                "reporte.\n" + ejecucion.stderr[-6000:]
            )
        resultado = raiz / "datos" / "diagnostico_ranking.json"
        if not resultado.is_file():
            raise FileNotFoundError(
                "El proceso aislado no generó su reporte."
            )
        reporte = json.loads(resultado.read_text(encoding="utf-8"))
    ruta_reporte = guardar_reporte(reporte)
    print(f"\nDiagnóstico guardado en: {ruta_reporte}")
    print("No se modificaron documentos ni la base vectorial original.")


def ejecutar_worker():
    # Este proceso se inicia únicamente desde la copia temporal.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    rag = importlib.import_module("servicios.rag_real")
    reporte = diagnosticar_casos(rag)
    ruta = Path(__file__).resolve().parent.parent / "datos" / "diagnostico_ranking.json"
    ruta.write_text(json.dumps(reporte, ensure_ascii=False, indent=2),
                    encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--worker":
        ejecutar_worker()
    elif len(sys.argv) == 1:
        ejecutar_diagnostico()
    else:
        raise SystemExit("Uso: python pruebas\\diagnosticar_ranking_rag.py")
