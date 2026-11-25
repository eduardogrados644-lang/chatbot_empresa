"""Pruebas aisladas del versionado RAG y sincronización segura.

Copia módulos a un directorio temporal; ChromaDB y el modelo son simulados.
NO modifica conocimiento/, chroma_db/ ni datos/ del proyecto del usuario.
"""

import ast
import importlib
import importlib.util
import json
import shutil
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

PROYECTO = Path(__file__).resolve().parent.parent
MODULOS = (
    "cache",
    "generar_embeddings",
    "detector_conflictos",
    "sincronizador",
)


class ColeccionFalsa:
    def __init__(self, nombre, motor):
        self.name = nombre
        self.motor = motor
        self.items = {}

    def add(self, ids, documents, metadatas):
        if self.motor.fallar_al_agregar:
            raise RuntimeError("Fallo simulado de embeddings")
        for identificador, contenido, metadata in zip(
            ids, documents, metadatas, strict=True
        ):
            if identificador in self.items:
                raise ValueError("Identificador duplicado")
            self.items[identificador] = (contenido, metadata)

    def count(self):
        return len(self.items)


class MotorChromaFalso:
    def __init__(self):
        self.colecciones = {"empresa_kb": ColeccionFalsa("empresa_kb", self)}
        self.fallar_al_agregar = False

    def cliente(self, path):
        del path
        return self

    def list_collections(self):
        return list(self.colecciones.values())

    def create_collection(self, name, embedding_function, metadata):
        del embedding_function, metadata
        if name in self.colecciones:
            raise ValueError("Colección existente")
        coleccion = ColeccionFalsa(name, self)
        self.colecciones[name] = coleccion
        return coleccion

    def delete_collection(self, name):
        del self.colecciones[name]

    def get_collection(self, name, embedding_function):
        del embedding_function
        return self.colecciones[name]


class PruebasSeguridadSincronizacion(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.raiz = Path(self.temporal.name) / "chatbot"
        (self.raiz / "servicios").mkdir(parents=True)
        for nombre in MODULOS:
            shutil.copy2(PROYECTO / f"{nombre}.py", self.raiz / f"{nombre}.py")
        shutil.copy2(
            PROYECTO / "servicios" / "versionado_rag.py",
            self.raiz / "servicios" / "versionado_rag.py",
        )
        shutil.copy2(
            PROYECTO / "servicios" / "rag_real.py",
            self.raiz / "servicios" / "rag_real.py",
        )
        shutil.copy2(
            PROYECTO / "servicios" / "procesador_modular.py",
            self.raiz / "servicios" / "procesador_modular.py",
        )
        (self.raiz / "conocimiento").mkdir()
        (self.raiz / "datos").mkdir()
        self.ruta_doc = self.raiz / "conocimiento" / "servicios.txt"
        self.ruta_doc.write_text(
            "SERVICIOS\n\nOfrecemos soporte técnico para nuestros clientes.",
            encoding="utf-8",
        )

        self.motor = MotorChromaFalso()
        chroma = types.ModuleType("chromadb")
        chroma.PersistentClient = self.motor.cliente
        utilidades = types.ModuleType("chromadb.utils")
        funciones = types.ModuleType("chromadb.utils.embedding_functions")
        funciones.SentenceTransformerEmbeddingFunction = Mock(return_value=object())
        utilidades.embedding_functions = funciones
        chroma.utils = utilidades
        servicios = types.ModuleType("servicios")
        servicios.__path__ = [str(self.raiz / "servicios")]
        rag = types.ModuleType("servicios.rag_real")
        rag.recargar_rag = Mock()
        rag.obtener_coleccion = lambda: self.motor.colecciones[
            sys.modules["servicios.versionado_rag"].leer_coleccion_activa()
        ]
        self.rag_simulado = rag

        nuevos = {
            "chromadb": chroma,
            "chromadb.utils": utilidades,
            "chromadb.utils.embedding_functions": funciones,
            "servicios": servicios,
            "servicios.rag_real": rag,
        }
        self.modulos_previos = {
            nombre: sys.modules.get(nombre)
            for nombre in (*MODULOS, "servicios.versionado_rag", *nuevos)
        }
        for nombre in (*MODULOS, "servicios.versionado_rag"):
            sys.modules.pop(nombre, None)
        sys.modules.update(nuevos)
        sys.path.insert(0, str(self.raiz))
        self.addCleanup(self._restaurar_imports)

        self.versionado = importlib.import_module("servicios.versionado_rag")
        self.cache = importlib.import_module("cache")
        self.embeddings = importlib.import_module("generar_embeddings")
        self.sync = importlib.import_module("sincronizador")
        self.rag_simulado.obtener_coleccion = lambda: self.motor.colecciones[
            self.versionado.leer_coleccion_activa()
        ]

    def _restaurar_imports(self):
        sys.path.remove(str(self.raiz))
        for nombre, anterior in self.modulos_previos.items():
            if anterior is None:
                sys.modules.pop(nombre, None)
            else:
                sys.modules[nombre] = anterior

    def _estado(self):
        return self.sync.RUTA_ESTADO.read_bytes()

    def _iniciar(self):
        self.sync.sincronizar()
        return self.versionado.leer_coleccion_activa()

    def _actualizar(self):
        self.ruta_doc.write_text(
            "SERVICIOS\n\nAhora ofrecemos soporte técnico premium.",
            encoding="utf-8",
        )

    def test_01_coleccion_historica_compatible(self):
        self.assertEqual(self.versionado.leer_coleccion_activa(), "empresa_kb")

    def test_02_manifiesto_danado_no_se_sobrescribe(self):
        ruta = self.versionado.RUTA_MANIFIESTO
        ruta.write_text("{corrupto", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.versionado.publicar_coleccion_activa("empresa_kb")
        self.assertEqual(ruta.read_text(encoding="utf-8"), "{corrupto")

    def test_03_preparar_no_elimina_coleccion_anterior(self):
        nuevo = self.embeddings.preparar_base()
        self.assertNotEqual(nuevo, "empresa_kb")
        self.assertIn("empresa_kb", self.motor.colecciones)
        self.assertIn(nuevo, self.motor.colecciones)
        self.assertEqual(self.versionado.leer_coleccion_activa(), "empresa_kb")
        self.assertEqual(self.motor.colecciones[nuevo].count(), 1)

    def test_04_error_de_embeddings_conserva_coleccion_anterior(self):
        self.motor.fallar_al_agregar = True
        with self.assertRaises(RuntimeError):
            self.embeddings.preparar_base()
        self.assertEqual(list(self.motor.colecciones), ["empresa_kb"])

    def test_05_primera_sincronizacion_indexa_conocimiento(self):
        nombre = self._iniciar()
        self.assertNotEqual(nombre, "empresa_kb")
        self.assertIn(nombre, self.motor.colecciones)
        self.assertIn("empresa_kb", self.motor.colecciones)
        self.assertTrue(self.sync.RUTA_SNAPSHOT.exists())
        self.assertIsNotNone(self.sync.cargar_estado())
        self.assertFalse(self.sync.RUTA_TRANSACCION.exists())

    def test_06_modificacion_renueva_coleccion_e_invalida_cache(self):
        anterior = self._iniciar()
        self.cache.guardar_cache("¿Qué servicio?", "respuesta antigua", "clienteA")
        self._actualizar()
        with (
            patch.object(self.sync, "resolver_conflictos", return_value=True),
            patch.object(self.sync, "revisar_modificaciones", return_value=True),
        ):
            self.sync.sincronizar()
        nuevo = self.versionado.leer_coleccion_activa()
        self.assertNotEqual(nuevo, anterior)
        self.assertIn(anterior, self.motor.colecciones)
        self.assertIsNone(self.cache.buscar_cache("¿Qué servicio?", "clienteA"))
        self.assertFalse(self.sync.RUTA_TRANSACCION.exists())
        self.assertFalse(self.sync.RUTA_SNAPSHOT_RESERVA.exists())

    def test_07_fallo_recarga_revierte_snapshot_estado_y_puntero(self):
        anterior = self._iniciar()
        estado_previo = self._estado()
        snapshot_previo = (
            self.sync.RUTA_SNAPSHOT / "servicios.txt"
        ).read_bytes()
        self._actualizar()
        self.rag_simulado.recargar_rag.side_effect = [
            RuntimeError("Falló recarga"), None
        ]
        with (
            patch.object(self.sync, "resolver_conflictos", return_value=True),
            patch.object(self.sync, "revisar_modificaciones", return_value=True),
            self.assertRaises(RuntimeError),
        ):
            self.sync.sincronizar()
        self.assertEqual(self.versionado.leer_coleccion_activa(), anterior)
        self.assertEqual(self._estado(), estado_previo)
        self.assertEqual(
            (self.sync.RUTA_SNAPSHOT / "servicios.txt").read_bytes(),
            snapshot_previo,
        )
        self.assertIn(anterior, self.motor.colecciones)
        self.assertFalse(self.sync.RUTA_TRANSACCION.exists())

    def test_08_si_falla_cache_no_publica_nueva_version(self):
        anterior = self._iniciar()
        estado_previo = self._estado()
        self._actualizar()
        with (
            patch.object(self.sync, "resolver_conflictos", return_value=True),
            patch.object(self.sync, "revisar_modificaciones", return_value=True),
            patch.object(self.sync, "limpiar_cache", side_effect=OSError("Error")),
            self.assertRaises(OSError),
        ):
            self.sync.sincronizar()
        self.assertEqual(self.versionado.leer_coleccion_activa(), anterior)
        self.assertEqual(self._estado(), estado_previo)

    def test_09_estado_danado_no_se_reemplaza(self):
        self.sync.RUTA_ESTADO.write_text("{dañado", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.sync.sincronizar()
        self.assertEqual(self.sync.RUTA_ESTADO.read_text(encoding="utf-8"), "{dañado")

    def test_10_falta_snapshot_no_se_regenera_con_cambios(self):
        anterior = self._iniciar()
        shutil.rmtree(self.sync.RUTA_SNAPSHOT)
        self._actualizar()
        with self.assertRaises(RuntimeError):
            self.sync.sincronizar()
        self.assertEqual(self.versionado.leer_coleccion_activa(), anterior)

    def test_11_recuperacion_de_transaccion_interrumpida(self):
        anterior = self._iniciar()
        estado_anterior = self.sync.RUTA_ESTADO.read_text(encoding="utf-8")
        snapshot_anterior = (
            self.sync.RUTA_SNAPSHOT / "servicios.txt"
        ).read_text(encoding="utf-8")
        self._actualizar()
        nuevo = self.embeddings.preparar_base()
        os_rename = self.sync.os.replace
        os_rename(self.sync.RUTA_SNAPSHOT, self.sync.RUTA_SNAPSHOT_RESERVA)
        self.sync.RUTA_SNAPSHOT.mkdir()
        shutil.copy2(self.ruta_doc, self.sync.RUTA_SNAPSHOT / "servicios.txt")
        self.sync.guardar_estado(self.sync.analizar_conocimiento_actual())
        self.versionado.publicar_coleccion_activa(nuevo)
        diario = {
            "version": 1,
            "completada": False,
            "coleccion_anterior": anterior,
            "habia_manifiesto": True,
            "habia_snapshot": True,
            "estado_anterior": estado_anterior,
        }
        self.sync.RUTA_TRANSACCION.write_text(
            json.dumps(diario), encoding="utf-8"
        )
        self.sync._recuperar_si_hay_transaccion()
        self.assertEqual(self.versionado.leer_coleccion_activa(), anterior)
        self.assertEqual(self.sync.RUTA_ESTADO.read_text(encoding="utf-8"), estado_anterior)
        self.assertEqual(
            (self.sync.RUTA_SNAPSHOT / "servicios.txt").read_text(
                encoding="utf-8"
            ),
            snapshot_anterior,
        )
        self.assertFalse(self.sync.RUTA_TRANSACCION.exists())

    def test_12_lector_rag_reconoce_cambio_sin_reiniciar(self):
        # Carga el lector REAL, pero con Chroma y embeddings simulados.
        ruta = self.raiz / "servicios" / "rag_real.py"
        especificacion = importlib.util.spec_from_file_location(
            "rag_real_prueba_aislada", ruta
        )
        lector = importlib.util.module_from_spec(especificacion)
        especificacion.loader.exec_module(lector)
        lector.RUTA_CHROMA.mkdir(parents=True)
        self.assertIs(lector.obtener_coleccion(), self.motor.colecciones["empresa_kb"])
        nuevo = self.embeddings.preparar_base()
        self.versionado.publicar_coleccion_activa(nuevo)
        self.assertIs(lector.obtener_coleccion(), self.motor.colecciones[nuevo])

    def test_13_version_cache_separa_respuestas_viejas(self):
        self.cache.guardar_cache("Precio", "S/ 10", "cliente1")
        self.assertEqual(self.cache.buscar_cache("Precio", "cliente1"), "S/ 10")
        nuevo = self.embeddings.preparar_base()
        self.versionado.publicar_coleccion_activa(nuevo)
        self.assertIsNone(self.cache.buscar_cache("Precio", "cliente1"))

    def test_14_los_bloqueos_impiden_dos_sincronizaciones(self):
        dentro = 0
        maximo = 0
        entrada = threading.Lock()

        def tarea():
            nonlocal dentro, maximo
            with self.versionado.bloqueo_sincronizacion():
                with entrada:
                    dentro += 1
                    maximo = max(maximo, dentro)
                threading.Event().wait(0.01)
                with entrada:
                    dentro -= 1

        hilos = [threading.Thread(target=tarea) for _ in range(6)]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join(timeout=5)
        self.assertTrue(all(not hilo.is_alive() for hilo in hilos))
        self.assertEqual(maximo, 1)

    def test_15_reconstruccion_manual_es_segura(self):
        nuevo = self.embeddings.reconstruir_base()
        self.assertEqual(self.versionado.leer_coleccion_activa(), nuevo)
        self.assertIn("empresa_kb", self.motor.colecciones)

    def test_16_respuesta_en_vuelo_no_contamina_la_cache_nueva(self):
        version_anterior = self.versionado.leer_coleccion_activa()
        nueva = self.embeddings.preparar_base()
        self.versionado.publicar_coleccion_activa(nueva)
        self.cache.guardar_cache(
            "Precio", "Respuesta anterior", "cliente1",
            version_rag=version_anterior,
        )
        self.assertIsNone(self.cache.buscar_cache("Precio", "cliente1"))

    def test_17_chatbot_fija_la_version_antes_de_consultar(self):
        arbol = ast.parse((PROYECTO / "chatbot.py").read_text(encoding="utf-8"))
        funciones = {
            nodo.name: nodo
            for nodo in arbol.body
            if isinstance(nodo, ast.FunctionDef)
        }
        for nombre in ("intentar_resolver_consulta", "procesar_mensaje"):
            llamadas = [
                nodo for nodo in ast.walk(funciones[nombre])
                if isinstance(nodo, ast.Call)
            ]
            guardados = [
                nodo for nodo in llamadas
                if isinstance(nodo.func, ast.Name)
                and nodo.func.id == "guardar_cache"
            ]
            self.assertEqual(len(guardados), 1)
            self.assertIn(
                "version_rag",
                [item.arg for item in guardados[0].keywords],
            )

    def test_18_recuperacion_preserva_bytes_crlf_de_windows(self):
        anterior = self._iniciar()
        estado_inicial = self._estado()
        estado_windows = estado_inicial.replace(b"\r\n", b"\n").replace(
            b"\n", b"\r\n"
        )
        self.sync.RUTA_ESTADO.write_bytes(estado_windows)
        self._actualizar()
        self.rag_simulado.recargar_rag.side_effect = [
            RuntimeError("Error simulado de recarga"), None
        ]
        with (
            patch.object(self.sync, "resolver_conflictos", return_value=True),
            patch.object(self.sync, "revisar_modificaciones", return_value=True),
            self.assertRaises(RuntimeError),
        ):
            self.sync.sincronizar()

        self.assertEqual(self.versionado.leer_coleccion_activa(), anterior)
        self.assertEqual(self._estado(), estado_windows)
        self.assertFalse(self.sync.RUTA_TRANSACCION.exists())



    def test_19_multiformato_indexa_y_preserva_ultimo_indice_si_falla(self):
        from docx import Document
        from openpyxl import Workbook
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        conocimiento = self.raiz / "conocimiento"
        (conocimiento / "manual.md").write_text("Manual ficticio de prueba", encoding="utf-8")
        (conocimiento / "precios.csv").write_text("producto,precio\nFicticio,10", encoding="utf-8")
        (conocimiento / "datos.json").write_text('{"empresa": "Empresa ficticia"}', encoding="utf-8")
        doc = Document()
        doc.add_paragraph("Garantia Word ficticia")
        doc.save(str(conocimiento / "garantia.docx"))
        libro = Workbook()
        libro.active["A1"] = "Inventario Excel ficticio"
        libro.save(str(conocimiento / "inventario.xlsx"))
        libro.close()
        escritor = PdfWriter()
        pagina = escritor.add_blank_page(width=595, height=842)
        fuente = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        ref = escritor._add_object(fuente)
        pagina[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): ref}),
        })
        contenido = DecodedStreamObject()
        contenido.set_data(b"BT /F1 12 Tf 72 750 Td (Catalogo PDF ficticio) Tj ET")
        pagina[NameObject("/Contents")] = escritor._add_object(contenido)
        escritor.write(str(conocimiento / "catalogo.pdf"))

        nueva = self._iniciar()
        self.assertEqual(self.motor.colecciones[nueva].count(), 7)
        self.assertEqual(len(self.sync.cargar_estado()["archivos"]), 7)
        for nombre in ("manual.md", "precios.csv", "datos.json", "garantia.docx", "inventario.xlsx", "catalogo.pdf"):
            self.assertEqual((self.sync.RUTA_SNAPSHOT / nombre).read_bytes(),
                             (conocimiento / nombre).read_bytes())

        snapshot_seguro = (self.sync.RUTA_SNAPSHOT / "garantia.docx").read_bytes()
        (conocimiento / "garantia.docx").write_bytes(b"No es un documento Word valido")
        with self.assertRaises(ValueError):
            self.sync.sincronizar()
        self.assertEqual(self.versionado.leer_coleccion_activa(), nueva)
        self.assertEqual((self.sync.RUTA_SNAPSHOT / "garantia.docx").read_bytes(), snapshot_seguro)
        self.assertFalse(self.sync.RUTA_TRANSACCION.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
