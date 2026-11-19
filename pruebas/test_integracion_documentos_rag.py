"""Pruebas multiformato sin red, modelo IA ni base ChromaDB.

Ejercitan funciones reales extraidas del modulo para evitar cargar en CI
las dependencias pesadas de embeddings. No reemplazan las pruebas de RAG real.
"""

import ast
import csv
import hashlib
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from servicios.procesador_modular import EXTRACTORES, procesar_documento_seguro

RAIZ = Path(__file__).resolve().parent.parent


def cargar_funciones(archivo, nombres, contexto):
    """Carga funciones reales sin importar ChromaDB ni servicios externos."""
    ruta = RAIZ / archivo
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    definiciones = [
        nodo for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
        and nodo.name in nombres
    ]
    hallados = {nodo.name for nodo in definiciones}
    if hallados != set(nombres):
        raise AssertionError(f"Faltan funciones en {archivo}: {set(nombres) - hallados}")
    modulo = ast.Module(body=definiciones, type_ignores=[])
    exec(compile(ast.fix_missing_locations(modulo), str(ruta), "exec"), contexto)
    return contexto


class IntegracionDocumentalMultiformato(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name)
        self.conocimiento = self.raiz / "conocimiento"
        self.snapshot = self.raiz / "snapshot"
        self.conocimiento.mkdir()
        self.snapshot.mkdir()
        self.crear_documentos()

    def crear_documentos(self):
        nombres = {
            ".txt": "Informacion TXT ficticia",
            ".md": "Informacion Markdown ficticia",
            ".csv": "Informacion CSV ficticia",
            ".json": "Informacion JSON ficticia",
            ".docx": "Informacion Word ficticia",
            ".xlsx": "Informacion Excel ficticia",
            ".pdf": "Informacion PDF ficticia",
        }
        for carpeta in (self.conocimiento, self.snapshot):
            for extension, valor in nombres.items():
                ruta = carpeta / f"consulta{extension}"
                if extension in (".txt", ".md"):
                    ruta.write_text(valor, encoding="utf-8")
                elif extension == ".json":
                    ruta.write_text(json.dumps({"descripcion": valor}), encoding="utf-8")
                elif extension == ".csv":
                    with ruta.open("w", encoding="utf-8", newline="") as fd:
                        csv.writer(fd).writerow([valor])
                elif extension == ".docx":
                    doc = Document()
                    doc.add_paragraph(valor)
                    doc.save(str(ruta))
                elif extension == ".xlsx":
                    libro = Workbook()
                    libro.active["A1"] = valor
                    libro.save(str(ruta))
                    libro.close()
                else:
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
                    flujo = DecodedStreamObject()
                    flujo.set_data(
                        b"BT /F1 12 Tf 72 750 Td (Informacion PDF ficticia) Tj ET"
                    )
                    pagina[NameObject("/Contents")] = escritor._add_object(flujo)
                    escritor.write(str(ruta))

    def cargar_emb(self):
        contexto = {
            "RUTA_CONOCIMIENTO": self.conocimiento,
            "EXTRACTORES": EXTRACTORES,
            "procesar_documento_seguro": procesar_documento_seguro,
            "sha256": sha256,
            "obtener_fuente": lambda r: r.relative_to(self.conocimiento).as_posix(),
            "obtener_categoria": lambda r: "general",
            "obtener_tema": lambda r: r.stem.lower(),
            "crear_chunks": lambda texto: [texto],
            "detectar_rol": lambda texto: "contenido",
            "extraer_seccion": lambda texto: "general",
        }
        return cargar_funciones(
            "generar_embeddings.py", {"buscar_archivos", "cargar_documentos"}, contexto
        )

    def cargar_sync(self):
        contexto = {
            "RUTA_CONOCIMIENTO": self.conocimiento,
            "RUTA_SNAPSHOT": self.snapshot,
            "EXTRACTORES": EXTRACTORES,
            "procesar_documento_seguro": procesar_documento_seguro,
            "calcular_hash": lambda ruta: hashlib.sha256(ruta.read_bytes()).hexdigest(),
        }
        return cargar_funciones(
            "sincronizador.py",
            {"buscar_archivos", "verificar_snapshot", "_leer_contenido_para_revision",
             "leer_actual", "leer_snapshot"},
            contexto,
        )

    def cargar_detector(self):
        contexto = {
            "RUTA_CONOCIMIENTO": self.conocimiento,
            "RUTA_SNAPSHOT": self.snapshot,
            "EXTRACTORES": EXTRACTORES,
            "procesar_documento_seguro": procesar_documento_seguro,
            "dividir_enunciados": lambda texto: [texto] if texto else [],
            "comparar_enunciados": lambda nuevo, anterior: None,
        }
        return cargar_funciones(
            "detector_conflictos.py",
            {"leer_documento", "obtener_archivos_aceptados", "detectar_conflictos_archivo"},
            contexto,
        )

    def test_detecta_siete_formatos_en_indice_y_sincronizador(self):
        ext = set(EXTRACTORES)
        self.assertEqual(ext, {".txt", ".md", ".pdf", ".docx", ".xlsx", ".csv", ".json"})
        (self.conocimiento / "ignorar.exe").write_bytes(b"nada")
        self.assertEqual(
            {p.suffix for p in self.cargar_emb()["buscar_archivos"]()}, ext
        )
        self.assertEqual(
            {p.suffix for p in self.cargar_sync()["buscar_archivos"]()}, ext
        )

    def test_indice_recibe_contenido_y_metadatos_sin_ids_duplicados(self):
        documentos = self.cargar_emb()["cargar_documentos"]()
        self.assertEqual(len(documentos), 7)
        self.assertEqual(len({d["id"] for d in documentos}), 7)
        self.assertEqual({d["metadata"]["source"] for d in documentos},
                         {f"consulta{ext}" for ext in EXTRACTORES})
        for documento in documentos:
            self.assertTrue(documento["contenido"].strip())
            self.assertIn("Informacion", documento["contenido"])

    def test_ids_permanecen_estables_entre_indexaciones(self):
        carga = self.cargar_emb()["cargar_documentos"]
        ids1 = [d["id"] for d in carga()]
        ids2 = [d["id"] for d in carga()]
        self.assertEqual(ids1, ids2)

    def test_documento_corrupto_impide_indexacion(self):
        (self.conocimiento / "archivo_corrupto.pdf").write_bytes(b"no es pdf")
        with self.assertRaisesRegex(ValueError, "archivo_corrupto.pdf"):
            self.cargar_emb()["cargar_documentos"]()

    def test_pdf_sin_texto_no_se_indexa_en_silencio(self):
        vacio = PdfWriter()
        vacio.add_blank_page(width=595, height=842)
        vacio.write(str(self.conocimiento / "sin_texto.pdf"))
        with self.assertRaisesRegex(ValueError, "sin_texto.pdf"):
            self.cargar_emb()["cargar_documentos"]()

    def test_snapshot_verifica_hashes_binarios_y_excluye_otros(self):
        sincronizador = self.cargar_sync()
        (self.snapshot / "ignorar.exe").write_bytes(b"no")
        estado = {
            ruta.name: {"hash": hashlib.sha256(ruta.read_bytes()).hexdigest()}
            for ruta in self.snapshot.iterdir() if ruta.suffix in EXTRACTORES
        }
        sincronizador["verificar_snapshot"](self.snapshot, estado)
        (self.snapshot / "consulta.docx").write_bytes(b"cambio")
        with self.assertRaisesRegex(RuntimeError, "snapshot"):
            sincronizador["verificar_snapshot"](self.snapshot, estado)

    def test_lector_y_detector_extraen_documentos_binarios(self):
        sincronizador = self.cargar_sync()
        detector = self.cargar_detector()
        for extension, palabra in ((".docx", "Word"), (".xlsx", "Excel"), (".pdf", "PDF")):
            with self.subTest(extension=extension):
                nombre = f"consulta{extension}"
                self.assertIn(palabra, sincronizador["leer_actual"](nombre))
                self.assertIn(palabra, sincronizador["leer_snapshot"](nombre))
                self.assertIn(palabra, detector["leer_documento"](self.snapshot / nombre))
        self.assertEqual(len(detector["obtener_archivos_aceptados"]()), 7)
        self.assertEqual(detector["detectar_conflictos_archivo"]("consulta.docx"), [])

    def test_lector_no_oculta_documento_corrupto(self):
        (self.snapshot / "consulta.docx").write_bytes(b"archivo docx corrupto")
        with self.assertRaisesRegex(ValueError, "consulta.docx"):
            self.cargar_sync()["leer_snapshot"]("consulta.docx")
        with self.assertRaisesRegex(ValueError, "consulta.docx"):
            self.cargar_detector()["leer_documento"](self.snapshot / "consulta.docx")


if __name__ == "__main__":
    unittest.main(verbosity=2)
