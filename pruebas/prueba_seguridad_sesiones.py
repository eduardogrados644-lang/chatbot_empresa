
"""Pruebas de sesiones.py utilizando datos temporales."""

import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

# ==========================================
# CONFIGURACION DEL PROYECTO
# ==========================================

RUTA_PROYECTO = Path(__file__).resolve().parent.parent

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

import sesiones as s

# ==========================================
# PRUEBAS DE SEGURIDAD
# ==========================================

class PruebasSeguridadSesiones(unittest.TestCase):

    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)

        self.ruta = (
            Path(self.temporal.name)
            / "sesiones.json"
        )

        reemplazo = patch.object(
            s,
            "RUTA_SESIONES",
            self.ruta,
        )

        reemplazo.start()
        self.addCleanup(reemplazo.stop)

    # ======================================
    # PRUEBA 1: CREAR ARCHIVO
    # ======================================

    def test_01_crea_archivo_nuevo(self):
        self.assertFalse(self.ruta.exists())

        self.assertEqual(
            s.cargar_sesiones(),
            {},
        )

        self.assertTrue(self.ruta.exists())

    # ======================================
    # PRUEBA 2: OFERTA HUMANA
    # ======================================

    def test_02_oferta_y_limpieza_conservan_fallos(self):
        s.reiniciar_fallos("cliente_1")
        s.incrementar_fallos("cliente_1")

        s.guardar_oferta_humana(
            "cliente_1",
            "Necesito ayuda",
            "problema_no_resuelto",
            categoria="soporte",
            confianza=0.9,
        )

        oferta = s.obtener_oferta_humana(
            "cliente_1"
        )

        self.assertEqual(
            oferta["mensaje_origen"],
            "Necesito ayuda",
        )

        self.assertEqual(
            oferta["categoria"],
            "soporte",
        )

        self.assertEqual(
            oferta["confianza"],
            0.9,
        )

        s.limpiar_oferta_humana(
            "cliente_1"
        )

        self.assertIsNone(
            s.obtener_oferta_humana("cliente_1")
        )

        self.assertEqual(
            s.obtener_fallos("cliente_1"),
            1,
        )

        self.assertNotIn(
            "mensaje_origen",
            s.obtener_sesion("cliente_1"),
        )

    # ======================================
    # PRUEBA 3: CONCURRENCIA DE HILOS
    # ======================================

    def test_03_incrementos_desde_varios_hilos(self):

        def incrementar(_):
            s.incrementar_fallos(
                "cliente_concurrente"
            )

        with ThreadPoolExecutor(
            max_workers=8
        ) as ejecutor:
            list(
                ejecutor.map(
                    incrementar,
                    range(50),
                )
            )

        self.assertEqual(
            s.obtener_fallos("cliente_concurrente"),
            50,
        )

    # ======================================
    # PRUEBA 4: CLIENTES INDEPENDIENTES
    # ======================================

    def test_04_varios_clientes_independientes(self):

        def registrar(numero):
            s.guardar_oferta_humana(
                f"cliente_{numero}",
                "Consulta",
                "duda",
            )

        with ThreadPoolExecutor(
            max_workers=8
        ) as ejecutor:
            list(
                ejecutor.map(
                    registrar,
                    range(20),
                )
            )

        sesiones = s.cargar_sesiones()

        self.assertEqual(
            len(sesiones),
            20,
        )

        self.assertTrue(
            all(
                s.obtener_oferta_humana(
                    f"cliente_{numero}"
                ) is not None
                for numero in range(20)
            )
        )

    # ======================================
    # PRUEBA 5: REINICIAR FALLOS
    # ======================================

    def test_05_reiniciar_fallos(self):
        s.incrementar_fallos("cliente_2")
        s.incrementar_fallos("cliente_2")

        self.assertEqual(
            s.obtener_fallos("cliente_2"),
            2,
        )

        s.reiniciar_fallos("cliente_2")

        self.assertEqual(
            s.obtener_fallos("cliente_2"),
            0,
        )

    # ======================================
    # PRUEBA 6: JSON DAÑADO
    # ======================================

    def test_06_json_danado_no_se_sobrescribe(self):
        contenido = "{json_invalido"

        self.ruta.write_text(
            contenido,
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            s.cargar_sesiones()

        self.assertEqual(
            self.ruta.read_text(encoding="utf-8"),
            contenido,
        )

        with self.assertRaises(ValueError):
            s.guardar_sesiones(
                {"cliente": {}}
            )

        self.assertEqual(
            self.ruta.read_text(encoding="utf-8"),
            contenido,
        )

    # ======================================
    # PRUEBA 7: TIPO JSON INCORRECTO
    # ======================================

    def test_07_tipo_json_incorrecto_no_se_sobrescribe(self):
        self.ruta.write_text(
            "[]",
            encoding="utf-8",
        )

        with self.assertRaises(TypeError):
            s.cargar_sesiones()

        self.assertEqual(
            self.ruta.read_text(encoding="utf-8"),
            "[]",
        )

    # ======================================
    # PRUEBA 8: FALLO DE ESCRITURA
    # ======================================

    def test_08_fallo_de_guardado_conserva_archivo(self):
        s.actualizar_sesion(
            "cliente",
            {"dato": "original"},
        )

        antes = self.ruta.read_bytes()

        with (
            patch.object(
                s.os,
                "replace",
                side_effect=OSError(
                    "Fallo simulado"
                ),
            ),
            self.assertRaises(OSError),
        ):
            s.actualizar_sesion(
                "cliente",
                {"dato": "nuevo"},
            )

        self.assertEqual(
            self.ruta.read_bytes(),
            antes,
        )

    # ======================================
    # PRUEBA 9: ID NUMERICO
    # ======================================

    def test_09_id_numerico_es_consistente(self):
        s.incrementar_fallos(1234)

        self.assertEqual(
            s.obtener_fallos("1234"),
            1,
        )

        self.assertEqual(
            s.obtener_fallos(1234),
            1,
        )

    # ======================================
    # PRUEBA 10: VALIDACION DE DATOS
    # ======================================

    def test_10_no_acepta_datos_incorrectos(self):

        with self.assertRaises(TypeError):
            s.guardar_sesiones([])

        with self.assertRaises(TypeError):
            s.actualizar_sesion(
                "cliente",
                "texto",
            )

        with self.assertRaises(ValueError):
            s.obtener_sesion(None)

    # ======================================
    # PRUEBA 11: PROCESOS INDEPENDIENTES
    # ======================================

    def test_11_procesos_separados_no_pierden_incrementos(self):

        codigo = (
            "from pathlib import Path\n"
            "import sesiones\n"
            "import sys\n"
            "sesiones.RUTA_SESIONES = Path(sys.argv[1])\n"
            "for _ in range(10):\n"
            "    sesiones.incrementar_fallos('multiproceso')\n"
        )

        procesos = [
            subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    codigo,
                    str(self.ruta),
                ],
                cwd=str(RUTA_PROYECTO),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(4)
        ]

        for proceso in procesos:
            try:
                salida, error = proceso.communicate(
                    timeout=30
                )

            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.communicate()

                self.fail(
                    "Un proceso tardó demasiado "
                    "en terminar."
                )

            self.assertEqual(
                proceso.returncode,
                0,
                f"Proceso falló: {salida}\n{error}",
            )

        self.assertEqual(
            s.obtener_fallos("multiproceso"),
            40,
        )


# ==========================================
# EJECUTAR PRUEBAS
# ==========================================

if __name__ == "__main__":
    unittest.main(verbosity=2)
