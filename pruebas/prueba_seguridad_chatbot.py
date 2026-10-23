"""Pruebas aisladas de chatbot.py; no ejecutan la IA ni usan datos reales."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_CHATBOT = RUTA_PROYECTO / "chatbot.py"


def cargar_chatbot_aislado():
    """Carga solo chatbot.py con dependencias simuladas en memoria."""
    def modulo(nombre, **funciones):
        objeto = types.ModuleType(nombre)
        for clave, valor in funciones.items():
            setattr(objeto, clave, valor)
        return objeto

    def vacia(*args, **kwargs):
        return None

    configuracion = {
        nombre: nombre
        for nombre in (
            "MENSAJE_CONFIRMACION_HUMANA_INVALIDA",
            "MENSAJE_CONTINUAR_BOT",
            "MENSAJE_DERIVACION_EXISTENTE",
            "MENSAJE_DERIVACION_NUEVA",
            "MENSAJE_EN_ATENCION",
            "MENSAJE_OFRECER_HUMANO",
            "MENSAJE_PENDIENTE",
            "MENSAJE_REINTENTAR_CONSULTA",
        )
    }
    modulos = {
        "cache": modulo("cache", buscar_cache=vacia, guardar_cache=vacia),
        "servicios.versionado_rag": modulo(
            "versionado_rag", leer_coleccion_activa=lambda: "empresa_kb"
        ),
        "config": modulo("config", **configuracion),
        "config_sistema": modulo("config_sistema", MAX_FALLOS_ANTES_HUMANO=3),
        "derivacion": modulo(
            "derivacion",
            agregar_mensaje_usuario=vacia,
            buscar_solicitud_abierta=vacia,
            obtener_codigo_caso=lambda caso: caso["codigo"],
            registrar_consulta=vacia,
        ),
        "normalizador": modulo("normalizador", normalizar_texto=lambda t: t.lower()),
        "sesiones": modulo(
            "sesiones",
            guardar_oferta_humana=vacia,
            incrementar_fallos=lambda *args: 1,
            limpiar_oferta_humana=vacia,
            obtener_oferta_humana=vacia,
            reiniciar_fallos=vacia,
        ),
        "servicios": modulo("servicios"),
        "servicios.detector_intencion": modulo(
            "servicios.detector_intencion",
            detectar_intencion=vacia,
            interpretar_confirmacion=vacia,
        ),
        "servicios.ia": modulo("servicios.ia", generar_respuesta=vacia),
        "servicios.rag": modulo("servicios.rag", consultar_rag=vacia),
        "servicios.validador_respuesta": modulo(
            "servicios.validador_respuesta", RESPUESTA_SIN_DATO="SIN_DATO"
        ),
    }
    modulos["servicios"].__path__ = []

    with patch.dict(sys.modules, modulos):
        spec = importlib.util.spec_from_file_location(
            "chatbot_prueba_aislado", RUTA_CHATBOT
        )
        if spec is None or spec.loader is None:
            raise RuntimeError("No se pudo cargar chatbot.py")
        cargado = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cargado)
    return cargado


class PruebasChatbot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = cargar_chatbot_aislado()

    def test_01_caso_atendido_no_usa_ia_y_guarda_mensaje(self):
        bot = self.bot
        caso = {"codigo": "CASO-001", "estado": "en_atencion"}
        with (
            patch.object(bot, "buscar_solicitud_abierta", return_value=caso),
            patch.object(bot, "agregar_mensaje_usuario", return_value=caso) as guardar,
            patch.object(bot, "buscar_cache") as cache,
            patch.object(bot, "consultar_rag") as rag,
            patch.object(bot, "generar_respuesta") as ia,
        ):
            respuesta = bot.procesar_mensaje("Necesito ayuda", "cliente1")
        guardar.assert_called_once_with("cliente1", "Necesito ayuda")
        cache.assert_not_called()
        rag.assert_not_called()
        ia.assert_not_called()
        self.assertIn("MENSAJE_EN_ATENCION", respuesta)
        self.assertIn("CASO-001", respuesta)

    def test_02_caso_pendiente_tambien_registra_y_no_usa_ia(self):
        bot = self.bot
        caso = {"codigo": "CASO-002", "estado": "pendiente"}
        with (
            patch.object(bot, "buscar_solicitud_abierta", return_value=caso),
            patch.object(bot, "agregar_mensaje_usuario", return_value=caso) as guardar,
            patch.object(bot, "consultar_rag") as rag,
            patch.object(bot, "buscar_cache") as cache,
        ):
            respuesta = bot.procesar_mensaje("Otra pregunta", "cliente2")
        guardar.assert_called_once_with("cliente2", "Otra pregunta")
        rag.assert_not_called()
        cache.assert_not_called()
        self.assertIn("MENSAJE_PENDIENTE", respuesta)

    def test_03_caso_cerrado_antes_de_guardar_no_confirma_registro(self):
        bot = self.bot
        caso = {"codigo": "CASO-003", "estado": "en_atencion"}
        with (
            patch.object(bot, "buscar_solicitud_abierta", return_value=caso),
            patch.object(bot, "agregar_mensaje_usuario", return_value=None),
        ):
            respuesta = bot.procesar_mensaje("Mensaje", "cliente3")
        self.assertEqual(respuesta, bot.MENSAJE_REINTENTAR_CONSULTA)

    def test_04_sin_caso_abierto_la_cache_sigue_funcionando(self):
        bot = self.bot
        with (
            patch.object(bot, "buscar_solicitud_abierta", return_value=None),
            patch.object(bot, "obtener_oferta_humana", return_value=None),
            patch.object(bot, "detectar_intencion", return_value={
                "requiere_humano": False,
                "intencion": "consulta_normal",
                "ofrecer_humano": False,
            }),
            patch.object(bot, "buscar_cache", return_value="Respuesta conocida"),
            patch.object(bot, "reiniciar_fallos") as reiniciar,
        ):
            respuesta = bot.procesar_mensaje("Horario", "cliente4")
        self.assertEqual(respuesta, "Respuesta conocida")
        reiniciar.assert_called_once_with("cliente4")

    def test_05_si_falla_registro_no_se_borra_oferta(self):
        bot = self.bot
        oferta = {"mensaje_origen": "Necesito ayuda"}
        with (
            patch.object(bot, "obtener_oferta_humana", return_value=oferta),
            patch.object(bot, "interpretar_confirmacion", return_value=True),
            patch.object(bot, "crear_caso_humano", side_effect=OSError("Fallo simulado")),
            patch.object(bot, "limpiar_oferta_humana") as limpiar,
            patch.object(bot, "reiniciar_fallos") as reiniciar,
            self.assertRaises(OSError),
        ):
            bot.procesar_confirmacion_humana("si", "cliente5")
        limpiar.assert_not_called()
        reiniciar.assert_not_called()

    def test_06_confirmacion_se_guarda_antes_de_limpiar(self):
        bot = self.bot
        eventos = []
        oferta = {"mensaje_origen": "Ayuda"}
        with (
            patch.object(bot, "obtener_oferta_humana", return_value=oferta),
            patch.object(bot, "interpretar_confirmacion", return_value=True),
            patch.object(bot, "crear_caso_humano", side_effect=lambda **kw: (
                eventos.append("registrar") or
                {"codigo": "CASO-004", "creada": True, "estado": "pendiente"}
            )),
            patch.object(bot, "agregar_mensaje_usuario", side_effect=lambda *args: (
                eventos.append("guardar_confirmacion") or {"id": 4}
            )),
            patch.object(
                bot, "limpiar_oferta_humana",
                side_effect=lambda *args: eventos.append("limpiar"),
            ),
            patch.object(
                bot, "reiniciar_fallos",
                side_effect=lambda *args: eventos.append("reiniciar"),
            ),
        ):
            respuesta = bot.procesar_confirmacion_humana("si", "cliente6")
        self.assertEqual(
            eventos,
            ["registrar", "guardar_confirmacion", "limpiar", "reiniciar"],
        )
        self.assertIn("CASO-004", respuesta)


if __name__ == "__main__":
    unittest.main(verbosity=2)
