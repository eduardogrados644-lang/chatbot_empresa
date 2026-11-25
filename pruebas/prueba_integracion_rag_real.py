r"""Prueba del RAG con ChromaDB y embeddings reales en una copia temporal.

No lee documentos empresariales ni modifica datos, conocimiento o chroma_db
originales. Copia exclusivamente los módulos de código necesarios.

Ejecutar desde la raíz de chatbot_whatsapp:
    .venv\Scripts\python.exe pruebas\prueba_integracion_rag_real.py
"""

import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
ARCHIVOS_NECESARIOS = (
    "cache.py",
    "detector_conflictos.py",
    "generar_embeddings.py",
    "sincronizador.py",
    "servicios/procesador_modular.py",
    "servicios/rag_real.py",
    "servicios/versionado_rag.py",
)
RUTA_DOCUMENTO = Path("conocimiento/servicios/reparacion_impresoras.txt")
PREGUNTA_PRUEBA = "¿Realizan reparación de impresoras?"
TEXTO_PRIMERA_VERSION = (
    "REPARACION DE IMPRESORAS\n\n"
    "PREGUNTA: ¿Realizan reparación de impresoras?\n"
    "RESPUESTA: Sí, realizamos reparación de impresoras. "
    "El diagnóstico técnico se efectúa en nuestro taller. "
    "La atención de impresoras requiere llevar el equipo al taller.\n"
)
TEXTO_SEGUNDA_VERSION = (
    "REPARACION DE IMPRESORAS\n\n"
    "PREGUNTA: ¿Realizan reparación de impresoras?\n"
    "RESPUESTA: Sí, realizamos reparación de impresoras. "
    "El diagnóstico técnico se efectúa a domicilio. "
    "La atención de impresoras incluye la visita de un técnico al cliente.\n"
)
TEXTO_TERCERA_VERSION = (
    "REPARACION DE IMPRESORAS\n\n"
    "PREGUNTA: ¿Realizan reparación de impresoras?\n"
    "RESPUESTA: Sí, realizamos reparación de impresoras. "
    "El servicio de reparación se ofrece exclusivamente por videollamada. "
    "No hay atención presencial para impresoras.\n"
)


def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)


def preparar_proyecto_aislado(destino):
    """Copia solo código Python, nunca datos ni índices del proyecto real."""
    for relativa in ARCHIVOS_NECESARIOS:
        origen = RUTA_PROYECTO / relativa
        if not origen.is_file():
            raise FileNotFoundError(
                f"Falta {relativa}. Comprueba que instalaste todos los archivos "
                "de la actualización segura del RAG."
            )
        salida = destino / relativa
        salida.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, salida)

    (destino / "datos").mkdir(parents=True, exist_ok=True)
    documento = destino / RUTA_DOCUMENTO
    documento.parent.mkdir(parents=True, exist_ok=True)
    documento.write_text(TEXTO_PRIMERA_VERSION, encoding="utf-8")


def obtener_modulos_aislados(raiz):
    """Solo se llama desde el proceso hijo creado para esta prueba."""
    sys.path.insert(0, str(raiz))

    cache = importlib.import_module("cache")
    detector_conflictos = importlib.import_module("detector_conflictos")
    procesador_modular = importlib.import_module("servicios.procesador_modular")
    generar_embeddings = importlib.import_module("generar_embeddings")
    sincronizador = importlib.import_module("sincronizador")
    rag_real = importlib.import_module("servicios.rag_real")
    versionado_rag = importlib.import_module("servicios.versionado_rag")

    modulos = (
        cache,
        detector_conflictos,
        procesador_modular,
        generar_embeddings,
        sincronizador,
        rag_real,
        versionado_rag,
    )
    for modulo in modulos:
        archivo = Path(modulo.__file__).resolve()
        comprobar(
            archivo.is_relative_to(raiz),
            f"Se importó un módulo fuera de la copia temporal: {archivo}",
        )

    comprobar(
        Path(generar_embeddings.RUTA_CHROMA).resolve()
        == (raiz / "chroma_db").resolve(),
        "La indexación apunta a una base vectorial fuera de la copia temporal.",
    )
    comprobar(
        Path(sincronizador.RUTA_CONOCIMIENTO).resolve()
        == (raiz / "conocimiento").resolve(),
        "La sincronización apunta al conocimiento original.",
    )
    comprobar(
        Path(versionado_rag.RUTA_MANIFIESTO).resolve()
        == (raiz / "datos" / "rag_activo.json").resolve(),
        "El manifiesto RAG apunta a la carpeta de datos original.",
    )

    return cache, sincronizador, rag_real, versionado_rag


def consultar_y_verificar(rag_real, esperado, prohibido):
    """Consulta el modelo y ChromaDB reales; no sustituye embeddings."""
    respuesta = rag_real.consultar_rag(PREGUNTA_PRUEBA)
    comprobar(respuesta.get("encontrado"), "El RAG no recuperó el documento.")
    contenido = respuesta.get("contenido", "").lower()
    comprobar(
        esperado in contenido,
        f"El RAG no devolvió el contenido esperado: {contenido[:350]}",
    )
    comprobar(
        prohibido not in contenido,
        "El RAG recuperó información de otra versión del conocimiento.",
    )
    fuente = RUTA_DOCUMENTO.relative_to("conocimiento").as_posix()
    comprobar(
        fuente in respuesta.get("fuentes", []),
        "La fuente recuperada no corresponde al documento temporal.",
    )


def fase_inicial(raiz):
    cache, sincronizador, rag_real, versionado_rag = obtener_modulos_aislados(raiz)

    print("FASE 1: indexación y consulta con embeddings reales", flush=True)
    sincronizador.sincronizar()
    primera = versionado_rag.leer_coleccion_activa()
    comprobar(primera.startswith("empresa_kb_v_"), "No se publicó una versión.")
    coleccion = rag_real.obtener_coleccion()
    comprobar(coleccion is not None, "No se puede abrir la colección nueva.")
    comprobar(coleccion.name == primera, "La colección activa es incorrecta.")
    comprobar(coleccion.count() == 1, "El índice no contiene el chunk esperado.")
    consultar_y_verificar(rag_real, "en nuestro taller", "a domicilio")

    cache.guardar_cache(PREGUNTA_PRUEBA, "respuesta_antigua", "cliente_test")
    comprobar(
        cache.buscar_cache(PREGUNTA_PRUEBA, "cliente_test")
        == "respuesta_antigua",
        "No se logró preparar la entrada de caché inicial.",
    )
    (raiz / "primera_version.txt").write_text(primera, encoding="utf-8")
    print("OK: índice real, consulta y caché de la versión inicial", flush=True)


def fase_actualizacion(raiz):
    cache, sincronizador, rag_real, versionado_rag = obtener_modulos_aislados(raiz)
    chromadb = importlib.import_module("chromadb")

    print("FASE 2: persistencia, actualización y caché", flush=True)
    primera = (raiz / "primera_version.txt").read_text(encoding="utf-8")
    comprobar(
        versionado_rag.leer_coleccion_activa() == primera,
        "Se perdió la versión inicial al abrir otro proceso.",
    )
    consultar_y_verificar(rag_real, "en nuestro taller", "a domicilio")

    # Se automatizan solo las respuestas del operador, no los embeddings.
    sincronizador.solicitar_opcion = lambda _pregunta, _opcion: True
    sincronizador.solicitar_opcion_conflicto = lambda: "mantener"
    sincronizador.sincronizar()

    segunda = versionado_rag.leer_coleccion_activa()
    comprobar(segunda != primera, "El índice no cambió de versión.")
    coleccion = rag_real.obtener_coleccion()
    comprobar(coleccion is not None, "No se abrió el índice actualizado.")
    comprobar(coleccion.name == segunda, "El lector abrió la versión incorrecta.")
    comprobar(coleccion.count() == 1, "La nueva colección está incompleta.")
    consultar_y_verificar(rag_real, "a domicilio", "en nuestro taller")

    cliente = chromadb.PersistentClient(path=str(raiz / "chroma_db"))
    nombres = {item.name for item in cliente.list_collections()}
    comprobar(primera in nombres, "Se eliminó la colección anterior.")
    comprobar(segunda in nombres, "No existe la colección actualizada.")
    comprobar(
        cache.buscar_cache(PREGUNTA_PRUEBA, "cliente_test") is None,
        "La caché reutilizó una respuesta de la versión anterior.",
    )
    (raiz / "segunda_version.txt").write_text(segunda, encoding="utf-8")
    print("OK: persistencia, versión nueva y caché invalidada", flush=True)


def fase_recuperacion(raiz):
    _, sincronizador, rag_real, versionado_rag = obtener_modulos_aislados(raiz)

    print("FASE 3: fallo controlado y recuperación del estado", flush=True)
    segunda = (raiz / "segunda_version.txt").read_text(encoding="utf-8")
    ruta_estado = raiz / "datos" / "estado_conocimiento.json"
    ruta_snapshot = raiz / "datos" / "conocimiento_aceptado" / RUTA_DOCUMENTO.relative_to("conocimiento")
    estado_anterior = ruta_estado.read_bytes()
    snapshot_anterior = ruta_snapshot.read_bytes()

    sincronizador.solicitar_opcion = lambda _pregunta, _opcion: True
    sincronizador.solicitar_opcion_conflicto = lambda: "mantener"
    recarga_original = sincronizador.recargar_rag
    llamadas = 0

    def recarga_con_fallo():
        nonlocal llamadas
        llamadas += 1
        if llamadas == 1:
            raise RuntimeError("Fallo de recarga simulado para validar rollback")
        return recarga_original()

    with patch.object(sincronizador, "recargar_rag", recarga_con_fallo):
        try:
            sincronizador.sincronizar()
        except RuntimeError as error:
            comprobar(
                "Fallo de recarga simulado" in str(error),
                f"Ocurrió un error inesperado en lugar del simulado: {error}",
            )
        else:
            raise AssertionError("El fallo simulado no detuvo la publicación.")

    comprobar(llamadas >= 2, "No se ejecutó la recuperación de la recarga.")
    comprobar(
        versionado_rag.leer_coleccion_activa() == segunda,
        "No se restauró el puntero a la versión anterior.",
    )
    comprobar(ruta_estado.read_bytes() == estado_anterior, "El estado cambió tras el rollback.")
    comprobar(
        ruta_snapshot.read_bytes() == snapshot_anterior,
        "El snapshot aceptado cambió tras el rollback.",
    )
    comprobar(
        not (raiz / "datos" / ".sincronizacion_pendiente.json").exists(),
        "Quedó una transacción de recuperación sin resolver.",
    )
    comprobar(
        not (raiz / "datos" / "conocimiento_aceptado.resguardo").exists(),
        "Quedó un resguardo pendiente después de la recuperación.",
    )
    consultar_y_verificar(rag_real, "a domicilio", "por videollamada")
    print("OK: puntero, estado y snapshot anteriores restaurados", flush=True)


def ejecutar_fase(raiz, fase):
    if fase == "inicial":
        fase_inicial(raiz)
    elif fase == "actualizacion":
        fase_actualizacion(raiz)
    elif fase == "recuperacion":
        fase_recuperacion(raiz)
    else:
        raise ValueError("Fase de prueba desconocida.")


class PruebaIntegracionRagReal(unittest.TestCase):
    def test_indexar_consultar_actualizar_y_recuperar_chromadb_real(self):
        with tempfile.TemporaryDirectory(prefix="rag_real_aislado_") as temporal:
            raiz = Path(temporal) / "chatbot"
            raiz.mkdir()
            preparar_proyecto_aislado(raiz)

            entorno = os.environ.copy()
            entorno["PYTHONDONTWRITEBYTECODE"] = "1"
            entorno["PYTHONIOENCODING"] = "utf-8"
            entorno["TOKENIZERS_PARALLELISM"] = "false"
            entorno["ANONYMIZED_TELEMETRY"] = "FALSE"
            entorno["HF_HUB_DISABLE_TELEMETRY"] = "1"
            entorno.pop("PYTHONPATH", None)

            for fase in ("inicial", "actualizacion", "recuperacion"):
                if fase == "actualizacion":
                    (raiz / RUTA_DOCUMENTO).write_text(
                        TEXTO_SEGUNDA_VERSION, encoding="utf-8"
                    )
                elif fase == "recuperacion":
                    (raiz / RUTA_DOCUMENTO).write_text(
                        TEXTO_TERCERA_VERSION, encoding="utf-8"
                    )

                print(f"\nEjecutando fase real: {fase}", flush=True)
                limite = 900 if fase == "inicial" else 480
                try:
                    proceso = subprocess.run(
                        [
                            sys.executable,
                            "-B",
                            str(Path(__file__).resolve()),
                            "--fase-aislada",
                            str(raiz),
                            fase,
                        ],
                        cwd=str(raiz),
                        env=entorno,
                        check=False,
                        timeout=limite,
                    )
                except subprocess.TimeoutExpired:
                    self.fail(
                        f"La fase {fase} superó {limite} segundos. "
                        "Revisa la descarga del modelo y los recursos del equipo."
                    )
                self.assertEqual(
                    proceso.returncode,
                    0,
                    f"Falló la fase real '{fase}' en la copia temporal. "
                    "Revisa el mensaje anterior para identificar la causa.",
                )


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--fase-aislada":
        ejecutar_fase(Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        unittest.main(verbosity=2)
