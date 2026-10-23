"""Pruebas aisladas para diagnosticar_ranking_rag.py, sin ChromaDB real."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnosticar_ranking_rag as diagnostico


class ColeccionFicticia:
    name = "empresa_kb"

    def count(self):
        return 2

    def query(self, query_texts, n_results, include):
        if n_results != 2 or "distances" not in include:
            raise AssertionError("La consulta no pide los candidatos esperados")
        if not query_texts:
            raise AssertionError("La consulta está vacía")
        return {
            "documents": [["contenido no pertinente", "informacion adecuada"]],
            "metadatas": [[
                {"source": "incorrecta.txt", "category": "general",
                 "topic": "otro", "score": 0.8},
                {"source": "correcta.txt", "category": "general",
                 "topic": "recojo", "score": 0.7},
            ]],
            "distances": [[0.1, 0.15]],
        }


class RagFicticio:
    CANDIDATOS_INICIALES = 30
    DISTANCIA_MAXIMA_SEGURIDAD = 0.9
    BONIFICACION_IDENTIFICADOR = 0.2
    PENALIZACION_REGLA = 0.12
    PUNTAJE_MINIMO = 0.3
    PUNTAJE_MINIMO_SIN_TEMA = 0.46
    RELACION_MINIMA_RESULTADO_SECUNDARIO = 0.78
    MAX_RESULTADOS_FINALES = 3

    def obtener_coleccion(self):
        return ColeccionFicticia()

    def detectar_temas(self, pregunta):
        return ["recojo"]

    def es_multi_intencion(self, pregunta, temas):
        return False

    def consultar_rag(self, pregunta):
        return {"fuentes": ["incorrecta.txt", "correcta.txt"]}

    def expandir_consulta(self, pregunta, tema):
        return f"{pregunta} expandido"

    def obtener_objetos_especificos(self, pregunta, tema):
        return set()

    def extraer_identificadores(self, texto):
        return set()

    def construir_texto_candidato(self, documento, metadata):
        return documento

    def candidato_contiene_identificador(self, identificadores, texto):
        return True

    def obtener_categoria_metadata(self, metadata):
        return metadata["category"]

    def obtener_tema_metadata(self, metadata):
        return metadata["topic"]

    def calcular_puntaje_semantico(self, distancia):
        return 1 - distancia

    def calcular_puntaje_lexico(self, pregunta, texto):
        return 0.5

    def calcular_ajuste_categoria(self, tema, metadata):
        return 0.0

    def calcular_ajuste_topic(self, pregunta, metadata):
        return 0.0

    def calcular_ajuste_objeto_topic(self, objetos, metadata):
        return 0.0

    def calcular_puntaje_hibrido(self, pregunta, documento, metadata,
                                distancia, tema, objetos):
        return metadata["score"]


class PruebasDiagnosticoRanking(unittest.TestCase):
    def test_01_solo_analiza_los_ocho_casos_conocidos(self):
        self.assertEqual(
            [caso[0] for caso in diagnostico.CASOS],
            [7, 14, 23, 24, 25, 70, 72, 73],
        )
        self.assertTrue(all(caso[3] for caso in diagnostico.CASOS))

    def test_02_distingue_fuentes_y_top1(self):
        fuentes = ["otra.txt", "esperada.txt"]
        esperado = ("esperada.txt",)
        self.assertEqual(
            diagnostico.evaluar_fuentes(fuentes, esperado),
            {"fuente_valida": True, "top1_valido": False},
        )
        self.assertEqual(
            diagnostico.evaluar_fuentes(["esperada.txt"], esperado),
            {"fuente_valida": True, "top1_valido": True},
        )

    def test_03_no_duplica_fuentes_de_varios_chunks(self):
        items = [
            {"fuente": "a.txt"}, {"fuente": "a.txt"},
            {"fuente": "b.txt"},
        ]
        self.assertEqual(
            diagnostico.fuentes_de_resultados(items), ["a.txt", "b.txt"]
        )

    def test_04_guardado_genera_reportes_independientes(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta)
            primero = diagnostico.guardar_reporte({"numero": 1}, ruta)
            segundo = diagnostico.guardar_reporte({"numero": 2}, ruta)
            self.assertNotEqual(primero, segundo)
            self.assertEqual(json.loads(primero.read_text())["numero"], 1)
            self.assertEqual(json.loads(segundo.read_text())["numero"], 2)
            self.assertFalse(list(ruta.glob("*.tmp")))

    def test_05_fallo_guardado_no_deja_reporte_parcial(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta)
            with (
                patch.object(diagnostico.os, "replace", side_effect=OSError),
                self.assertRaises(OSError),
            ):
                diagnostico.guardar_reporte({"prueba": True}, ruta)
            self.assertEqual(list(ruta.iterdir()), [])

    def test_06_copia_no_incluye_documentos_ni_datos_privados(self):
        with tempfile.TemporaryDirectory() as carpeta:
            base = Path(carpeta)
            origen = base / "original"
            destino = base / "copia"
            (origen / "chroma_db").mkdir(parents=True)
            (origen / "chroma_db" / "indice.bin").write_bytes(b"datos")
            (origen / "datos").mkdir()
            (origen / "datos" / "rag_activo.json").write_text(
                '{"coleccion":"empresa_kb"}', encoding="utf-8"
            )
            (origen / "datos" / "sesiones.json").write_text(
                '{"cliente":1}', encoding="utf-8"
            )
            (origen / "conocimiento").mkdir()
            (origen / "conocimiento" / "secreto.txt").write_text(
                "Texto reservado", encoding="utf-8"
            )
            for nombre in diagnostico.ARCHIVOS_CODIGO:
                archivo = origen / nombre
                archivo.parent.mkdir(parents=True, exist_ok=True)
                archivo.write_text("# prueba\n", encoding="utf-8")
            with patch.object(diagnostico, "RUTA_PROYECTO", origen):
                diagnostico.preparar_copia(destino)
            self.assertTrue((destino / "chroma_db" / "indice.bin").exists())
            self.assertTrue((destino / "datos" / "rag_activo.json").exists())
            self.assertFalse((destino / "datos" / "sesiones.json").exists())
            self.assertFalse((destino / "conocimiento").exists())
            self.assertEqual(
                (origen / "datos" / "sesiones.json").read_text(),
                '{"cliente":1}',
            )

    def test_07_reproduce_orden_y_muestra_puntuaciones(self):
        rag = RagFicticio()
        variante = diagnostico.diagnosticar_variante(
            rag, rag.obtener_coleccion(), "consulta", "recojo", "original"
        )
        self.assertEqual(
            variante["fuentes_finales"], ["incorrecta.txt", "correcta.txt"]
        )
        self.assertEqual(variante["ranking_filtrado"][0]["puntaje"], 0.8)
        self.assertNotIn("_metadata", variante["ranking_filtrado"][0])
        self.assertNotIn("contenido", variante["ranking_filtrado"][0])

    def test_08_si_difiere_del_rag_real_no_publica_resultados(self):
        rag = RagFicticio()
        rag.consultar_rag = lambda pregunta: {"fuentes": ["diferente.txt"]}
        with self.assertRaisesRegex(AssertionError, "difiere"):
            diagnostico.diagnosticar_casos(rag)


if __name__ == "__main__":
    unittest.main(verbosity=2)
