"""Comprueba cache.py con datos temporales y sin ejecutar la IA real."""

import ast
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

import cache as c


class PruebasSeguridadCache(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = Path(carpeta.name) / "cache.json"
        cambio = patch.object(c, "RUTA_CACHE", self.ruta)
        cambio.start()
        self.addCleanup(cambio.stop)

    def test_01_crea_archivo(self):
        self.assertEqual(c.cargar_cache(), {})
        self.assertTrue(self.ruta.is_file())

    def test_02_aislamiento_entre_clientes(self):
        c.guardar_cache("horario", "Respuesta cliente A", "cliente_A")
        self.assertEqual(
            c.buscar_cache("horario", "cliente_A"),
            "Respuesta cliente A",
        )
        self.assertIsNone(c.buscar_cache("horario", "cliente_B"))
        c.guardar_cache("horario", "Respuesta cliente B", "cliente_B")
        self.assertEqual(
            c.buscar_cache("horario", "cliente_B"),
            "Respuesta cliente B",
        )
        self.assertEqual(
            c.buscar_cache("horario", "cliente_A"),
            "Respuesta cliente A",
        )

    def test_03_llamada_sin_usuario_no_comparte(self):
        c.guardar_cache("precio", "Respuesta general")
        self.assertIsNone(c.buscar_cache("precio"))
        self.assertEqual(c.cargar_cache(), {})

    def test_04_respuesta_vence(self):
        with patch.object(c.time, "time", return_value=1000.0):
            c.guardar_cache("envios", "Disponible", "cliente_A")
        with patch.object(c.time, "time", return_value=1899.0):
            self.assertEqual(
                c.buscar_cache("envios", "cliente_A"),
                "Disponible",
            )
        with patch.object(c.time, "time", return_value=1900.0):
            self.assertIsNone(c.buscar_cache("envios", "cliente_A"))

    def test_05_json_danado_se_conserva(self):
        texto = "{json_invalido"
        self.ruta.write_text(texto, encoding="utf-8")
        with self.assertRaises(ValueError):
            c.buscar_cache("horario", "cliente_A")
        with self.assertRaises(ValueError):
            c.guardar_cache("horario", "Respuesta", "cliente_A")
        self.assertEqual(self.ruta.read_text(encoding="utf-8"), texto)

    def test_06_tipo_incorrecto_no_se_sobrescribe(self):
        self.ruta.write_text("[]", encoding="utf-8")
        with self.assertRaises(TypeError):
            c.cargar_cache()
        with self.assertRaises(TypeError):
            c.limpiar_cache()
        self.assertEqual(self.ruta.read_text(encoding="utf-8"), "[]")

    def test_07_fallo_guardado_conserva_datos(self):
        c.guardar_cache("horario", "Primera", "cliente_A")
        antes = self.ruta.read_bytes()
        with (
            patch.object(c.os, "replace", side_effect=OSError("Fallo simulado")),
            self.assertRaises(OSError),
        ):
            c.guardar_cache("envios", "Segunda", "cliente_A")
        self.assertEqual(self.ruta.read_bytes(), antes)

    def test_08_actualizaciones_de_hilos(self):
        def guardar(numero):
            c.guardar_cache("horario", f"R{numero}", f"cliente_{numero}")
        with ThreadPoolExecutor(max_workers=8) as ejecutor:
            list(ejecutor.map(guardar, range(30)))
        for numero in range(30):
            self.assertEqual(
                c.buscar_cache("horario", f"cliente_{numero}"),
                f"R{numero}",
            )

    def test_09_procesos_independientes(self):
        codigo = (
            "from pathlib import Path\n"
            "import sys\n"
            "import cache\n"
            "cache.RUTA_CACHE = Path(sys.argv[1])\n"
            "base = int(sys.argv[2])\n"
            "for i in range(10):\n"
            "    n = base + i\n"
            "    cache.guardar_cache('hola', str(n), f'cliente_{n}')\n"
        )
        procesos = [
            subprocess.Popen(
                [sys.executable, "-c", codigo, str(self.ruta), str(i * 10)],
                cwd=str(RUTA_PROYECTO),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for i in range(4)
        ]
        for proceso in procesos:
            try:
                salida, error = proceso.communicate(timeout=40)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.communicate()
                self.fail("Un proceso excedió el límite de tiempo")
            self.assertEqual(proceso.returncode, 0, f"{salida}\n{error}")
        for n in range(40):
            self.assertEqual(
                c.buscar_cache("hola", f"cliente_{n}"),
                str(n),
            )

    def test_10_limpieza_borra_todas_las_entradas(self):
        c.guardar_cache("x", "Respuesta", "cliente_A")
        c.limpiar_cache()
        self.assertEqual(c.cargar_cache(), {})

    def test_11_cache_antigua_no_se_reutiliza(self):
        self.ruta.write_text(
            json.dumps({"horario": "respuesta antigua"}),
            encoding="utf-8",
        )
        self.assertIsNone(c.buscar_cache("horario", "cliente_A"))
        c.guardar_cache("horario", "respuesta nueva", "cliente_A")
        self.assertNotIn("horario", c.cargar_cache())
        self.assertEqual(
            c.buscar_cache("horario", "cliente_A"),
            "respuesta nueva",
        )

    def test_12_valida_tipos(self):
        with self.assertRaises(TypeError):
            c.buscar_cache(123, "cliente_A")
        with self.assertRaises(TypeError):
            c.guardar_cache("x", 123, "cliente_A")
        with self.assertRaises(TypeError):
            c.guardar_datos_cache([])


    def test_13_chatbot_transmite_identidad_a_la_cache(self):
        ruta = RUTA_PROYECTO / "chatbot.py"
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        llamadas = [
            nodo
            for nodo in ast.walk(arbol)
            if isinstance(nodo, ast.Call)
            and isinstance(nodo.func, ast.Name)
            and nodo.func.id in {"buscar_cache", "guardar_cache"}
        ]
        self.assertEqual(len(llamadas), 4)
        for llamada in llamadas:
            argumentos = {argumento.arg for argumento in llamada.keywords}
            self.assertIn("usuario_id", argumentos)


if __name__ == "__main__":
    unittest.main(verbosity=2)
