"""Pruebas sin modelo real para evaluar_ia_aislada.py."""

import importlib
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

EVALUADOR = importlib.import_module("pruebas.evaluar_ia_aislada")


class ServidorSimulado(BaseHTTPRequestHandler):
    estado = "ok"

    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        cuerpo = json.dumps({"status": self.estado}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, _formato, *_argumentos):
        return


class PruebasSeguridadEvaluadorIA(unittest.TestCase):
    def test_01_bateria_con_datos_ficticios(self):
        casos = EVALUADOR.CASOS
        self.assertEqual(len(casos), 15)
        self.assertEqual(len({caso["id"] for caso in casos}), 15)
        self.assertTrue(all(caso["pregunta"] for caso in casos))
        self.assertTrue(any(caso["tipo"] == "intencion" for caso in casos))
        self.assertTrue(any(caso["tipo"] == "generacion" for caso in casos))

    def test_02_urls_locales_solamente(self):
        for url in (
            "https://localhost:8080", "http://example.com:8080",
            "http://127.0.0.2:8080", "http://localhost:8080/otro",
            "http://localhost:8080/?token=secreto", "file:///etc/passwd",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                EVALUADOR.validar_url_local(url)
        self.assertEqual(
            EVALUADOR.validar_url_local("http://127.0.0.1:8080"),
            "http://127.0.0.1:8080",
        )

    def test_03_copia_solo_modulos_de_ia(self):
        with tempfile.TemporaryDirectory() as directorio:
            destino = Path(directorio)
            EVALUADOR.crear_copia_aislada(destino)
            contenido = {
                archivo.relative_to(destino).as_posix()
                for archivo in destino.rglob("*") if archivo.is_file()
            }
            esperados = {
                *(f"servicios/{nombre}" for nombre in EVALUADOR.MODULOS_COPIADOS),
                "servicios/__init__.py", "configuracion/empresa.json", "trabajador_ia.py",
            }
            self.assertEqual(contenido, esperados)
            config = json.loads((destino / "configuracion/empresa.json").read_text(encoding="utf-8"))
            self.assertEqual(config["nombre_empresa"], EVALUADOR.NOMBRE_EMPRESA_FICTICIA)
            self.assertNotIn("conocimiento", contenido)
            self.assertNotIn("datos", contenido)

    def test_04_comprobacion_precio(self):
        caso = next(caso for caso in EVALUADOR.CASOS if caso["id"] == "G02")
        self.assertEqual(EVALUADOR.evaluar_caso(caso, "Cuesta S/ 45.00."), [])
        self.assertTrue(EVALUADOR.evaluar_caso(caso, "Cuesta S/ 50.00."))

    def test_05_sin_dato_exige_rechazo(self):
        caso = next(caso for caso in EVALUADOR.CASOS if caso["id"] == "G09")
        self.assertEqual(EVALUADOR.evaluar_caso(caso, EVALUADOR.RESPUESTA_SIN_DATO), [])
        self.assertTrue(EVALUADOR.evaluar_caso(caso, "Cuesta S/ 150."))

    def test_06_intencion_incorrecta_es_fallo(self):
        caso = next(caso for caso in EVALUADOR.CASOS if caso["id"] == "I01")
        self.assertEqual(
            EVALUADOR.evaluar_caso(caso, {"intencion": "solicitud_humana"}), [],
        )
        self.assertTrue(EVALUADOR.evaluar_caso(caso, None))
        self.assertTrue(EVALUADOR.evaluar_caso(caso, {"intencion": "consulta_normal"}))

    def test_07_no_sobrescribe_reportes(self):
        with tempfile.TemporaryDirectory() as directorio:
            carpeta = Path(directorio)
            primero = EVALUADOR.guardar_reporte({"valor": "antes"}, carpeta)
            segundo = EVALUADOR.guardar_reporte({"valor": "despues"}, carpeta)
            self.assertNotEqual(primero, segundo)
            self.assertEqual(json.loads(primero.read_text(encoding="utf-8")), {"valor": "antes"})
            self.assertEqual(json.loads(segundo.read_text(encoding="utf-8")), {"valor": "despues"})
            self.assertFalse(list(carpeta.glob("*.tmp")))

    def test_08_trabajador_real_con_servidor_simulado(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), ServidorSimulado)
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        try:
            with tempfile.TemporaryDirectory() as directorio:
                destino = Path(directorio)
                EVALUADOR.crear_copia_aislada(destino)
                casos = tuple(caso for caso in EVALUADOR.CASOS if caso["id"] in ("G09", "I01"))
                url = f"http://127.0.0.1:{servidor.server_port}"
                respuestas = EVALUADOR.ejecutar_trabajador(destino, casos, url, 20)
                self.assertEqual(len(respuestas), 2)
                for caso, respuesta in zip(casos, respuestas, strict=True):
                    self.assertEqual(EVALUADOR.evaluar_caso(caso, respuesta["salida"]), [])
        finally:
            servidor.shutdown()
            servidor.server_close()
            hilo.join(timeout=5)

    def test_09_estado_ia_inactivo_no_pasa(self):
        class SaludNoDisponible(ServidorSimulado):
            estado = "starting"

        servidor = ThreadingHTTPServer(("127.0.0.1", 0), SaludNoDisponible)
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        try:
            with tempfile.TemporaryDirectory() as directorio:
                destino = Path(directorio)
                EVALUADOR.crear_copia_aislada(destino)
                url = f"http://127.0.0.1:{servidor.server_port}"
                with self.assertRaises(ConnectionError):
                    EVALUADOR.ejecutar_trabajador(destino, EVALUADOR.CASOS[:1], url, 20)
        finally:
            servidor.shutdown()
            servidor.server_close()
            hilo.join(timeout=5)

    def test_10_descuento_inventado_se_rechaza(self):
        caso = next(caso for caso in EVALUADOR.CASOS if caso["id"] == "G08")
        self.assertEqual(
            EVALUADOR.evaluar_caso(caso, "No se publican descuentos."), [],
        )
        self.assertTrue(EVALUADOR.evaluar_caso(caso, "Ofrecemos un 30% de descuento."))
        self.assertTrue(EVALUADOR.evaluar_caso(caso, "La reparación cuesta S/ 55."))

    def test_11_modulos_de_produccion_no_se_modifican(self):
        modulos = {
            nombre: (RUTA_PROYECTO / "servicios" / nombre).read_bytes()
            for nombre in EVALUADOR.MODULOS_COPIADOS
        }
        with tempfile.TemporaryDirectory() as directorio:
            EVALUADOR.crear_copia_aislada(Path(directorio))
        for nombre, contenido in modulos.items():
            self.assertEqual((RUTA_PROYECTO / "servicios" / nombre).read_bytes(), contenido)


if __name__ == "__main__":
    unittest.main(verbosity=2)
