"""Comprobaciones del evaluador de 100 consultas, sin abrir ChromaDB real."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import evaluar_rag_100 as evaluador


class ColeccionFicticia:
    name = "empresa_kb_prueba"

    def __init__(self, fuentes):
        self.fuentes = sorted(fuentes)

    def count(self):
        return len(self.fuentes)

    def get(self, *, include, limit, offset):
        if include != ["metadatas"]:
            raise ValueError("Solo se permiten metadatos")
        return {
            "metadatas": [
                {"source": fuente}
                for fuente in self.fuentes[offset:offset + limit]
            ]
        }


class PruebasEvaluacionRag(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        ruta = Path(temporal.name) / "datos"
        reemplazo = patch.object(evaluador, "RUTA_DATOS", ruta)
        reemplazo.start()
        self.addCleanup(reemplazo.stop)
        self.ruta = ruta

    @staticmethod
    def fuentes_completas():
        return {
            caso["fuentes_validas"][0]
            for caso in evaluador.CASOS
            if caso["esperado"]
        }

    def test_01_conserva_los_100_casos_originales(self):
        self.assertEqual(len(evaluador.CASOS), 100)
        self.assertEqual(
            sum(1 for caso in evaluador.CASOS if caso["esperado"]),
            75,
        )

    def test_02_evaluacion_genera_reportes_sin_sobrescribir(self):
        indice = ColeccionFicticia(self.fuentes_completas())
        casos = {caso["pregunta"]: caso for caso in evaluador.CASOS}

        def consultar(pregunta):
            caso = casos.get(pregunta)
            if caso is None or not caso["esperado"]:
                return {"encontrado": False, "fuentes": []}
            return {
                "encontrado": True,
                "fuentes": [caso["fuentes_validas"][0]],
            }

        modulo = SimpleNamespace(
            obtener_coleccion=lambda: indice,
            consultar_rag=consultar,
        )
        with (
            patch.object(evaluador, "import_module", return_value=modulo),
            redirect_stdout(StringIO()),
        ):
            evaluador.ejecutar()
            evaluador.ejecutar()

        reportes = sorted(self.ruta.glob("reporte_rag_100_*.json"))
        self.assertEqual(len(reportes), 2)
        for ruta in reportes:
            resultado = json.loads(ruta.read_text(encoding="utf-8"))
            self.assertEqual(len(resultado["resultados"]), 100)
            self.assertEqual(resultado["metricas"]["exactitud"], 1.0)
            self.assertEqual(resultado["metricas"]["fuente_top1"], 1.0)
            self.assertEqual(
                resultado["indice_real"]["coleccion"],
                indice.name,
            )

    def test_03_sin_coleccion_real_cancela_sin_reportes(self):
        modulo = SimpleNamespace(obtener_coleccion=lambda: None)
        with (
            patch.object(evaluador, "import_module", return_value=modulo),
            redirect_stdout(StringIO()),
            self.assertRaises(RuntimeError),
        ):
            evaluador.ejecutar()
        self.assertFalse(self.ruta.exists())

    def test_04_fuentes_incompletas_se_detectan_antes_de_consultar(self):
        consulta = Mock()
        modulo = SimpleNamespace(
            obtener_coleccion=lambda: ColeccionFicticia({"otra.txt"}),
            consultar_rag=consulta,
        )
        with (
            patch.object(evaluador, "import_module", return_value=modulo),
            redirect_stdout(StringIO()),
            self.assertRaises(RuntimeError),
        ):
            evaluador.ejecutar()
        consulta.assert_not_called()
        self.assertFalse(self.ruta.exists())

    def test_05_error_al_publicar_reporte_no_deja_archivo_incompleto(self):
        with (
            patch.object(
                evaluador.os,
                "replace",
                side_effect=OSError("Fallo simulado"),
            ),
            self.assertRaises(OSError),
        ):
            evaluador.guardar_reporte({}, [], {"coleccion": "prueba"})
        self.assertEqual(list(self.ruta.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
