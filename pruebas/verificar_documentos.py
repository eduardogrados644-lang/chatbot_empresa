
"""Pruebas con documentos ficticios para el procesador modular."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from servicios.procesador_modular import procesar_documento_seguro


class PruebasProcesadorDocumental(unittest.TestCase):
    """Comprueba formatos y errores sin datos empresariales."""

    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.carpeta = Path(self.temporal.name)

    def comprobar_documento(self, ruta, esperado):
        resultado = procesar_documento_seguro(str(ruta))

        self.assertIsInstance(resultado, dict)
        self.assertTrue(
            resultado.get("exito"),
            f"Error en {ruta.name}: {resultado}",
        )
        self.assertEqual(
            resultado.get("extension"),
            ruta.suffix.lower(),
        )
        self.assertIsInstance(
            resultado.get("metadatos"),
            dict,
        )
        self.assertIsInstance(
            resultado.get("contenido"),
            str,
        )
        self.assertIn(
            esperado,
            resultado["contenido"],
        )

        return resultado

    def comprobar_error(self, ruta):
        resultado = procesar_documento_seguro(ruta)

        self.assertIsInstance(resultado, dict)
        self.assertIs(resultado.get("exito"), False)
        self.assertIsInstance(resultado.get("error"), str)
        self.assertTrue(resultado["error"].strip())

    def test_txt(self):
        ruta = self.carpeta / "ejemplo.txt"
        ruta.write_text(
            "Empresa ficticia para pruebas TXT.",
            encoding="utf-8",
        )

        self.comprobar_documento(
            ruta,
            "Empresa ficticia",
        )

    def test_markdown(self):
        ruta = self.carpeta / "ejemplo.md"
        ruta.write_text(
            "# Documento ficticio Markdown",
            encoding="utf-8",
        )

        self.comprobar_documento(
            ruta,
            "Documento ficticio Markdown",
        )

    def test_json(self):
        ruta = self.carpeta / "ejemplo.json"

        ruta.write_text(
            json.dumps(
                {
                    "empresa": "Comercio ficticio",
                    "activo": True,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        self.comprobar_documento(
            ruta,
            "Comercio ficticio",
        )

    def test_csv(self):
        ruta = self.carpeta / "ejemplo.csv"

        with ruta.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(["producto", "precio"])
            escritor.writerow(["Teclado ficticio", "25"])

        self.comprobar_documento(
            ruta,
            "Teclado ficticio",
        )

    def test_docx(self):
        ruta = self.carpeta / "ejemplo.docx"

        documento = Document()
        documento.add_paragraph(
            "Documento Word ficticio."
        )
        documento.save(str(ruta))

        resultado = self.comprobar_documento(
            ruta,
            "Documento Word ficticio",
        )

        self.assertEqual(
            resultado["metadatos"].get("total_parrafos"),
            1,
        )

    def test_xlsx(self):
        ruta = self.carpeta / "ejemplo.xlsx"

        libro = Workbook()
        hoja = libro.active
        hoja.title = "Inventario"
        hoja.append(["producto", "precio"])
        hoja.append(["Monitor ficticio", 150])
        libro.save(str(ruta))
        libro.close()

        resultado = self.comprobar_documento(
            ruta,
            "Monitor ficticio",
        )

        self.assertEqual(
            resultado["metadatos"].get("total_hojas"),
            1,
        )

    def test_pdf(self):
        ruta = self.carpeta / "ejemplo.pdf"

        escritor = PdfWriter()
        pagina = escritor.add_blank_page(
            width=595,
            height=842,
        )

        fuente = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })

        referencia_fuente = escritor._add_object(fuente)

        pagina[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): referencia_fuente,
            }),
        })

        contenido = DecodedStreamObject()
        contenido.set_data(
            b"BT /F1 12 Tf 72 750 Td "
            b"(Documento PDF ficticio) Tj ET"
        )

        pagina[NameObject("/Contents")] = (
            escritor._add_object(contenido)
        )

        escritor.write(str(ruta))

        resultado = self.comprobar_documento(
            ruta,
            "Documento PDF ficticio",
        )

        self.assertEqual(
            resultado["metadatos"].get("total_paginas"),
            1,
        )

    def test_archivo_inexistente(self):
        ruta = self.carpeta / "no_existe.txt"

        self.comprobar_error(str(ruta))

    def test_formato_desconocido(self):
        ruta = self.carpeta / "ejemplo.xyz"
        ruta.write_text(
            "Contenido ficticio",
            encoding="utf-8",
        )

        self.comprobar_error(str(ruta))

    def test_json_danado(self):
        ruta = self.carpeta / "danado.json"
        ruta.write_text(
            '{"empresa": ',
            encoding="utf-8",
        )

        self.comprobar_error(str(ruta))

    def test_entrada_invalida(self):
        for entrada in (None, 123, [], {}):
            with self.subTest(entrada=repr(entrada)):
                self.comprobar_error(entrada)


if __name__ == "__main__":
    unittest.main(verbosity=2)
