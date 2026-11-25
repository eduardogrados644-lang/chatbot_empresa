"""Regresión de intenciones comunes sin IA ni datos empresariales reales."""

import unittest
from unittest.mock import patch

from servicios import detector_intencion as detector


class PruebasRegresionIntenciones(unittest.TestCase):
    def test_11_mensajes_con_reglas_comunes(self):
        casos = (
            ("quiero hablar con un asesor", "solicitud_humana"),
            ("necesito a alguien real", "solicitud_humana"),
            ("hay alguien que me pueda atender?", "solicitud_humana"),
            ("quiero hablar con un acesor", "solicitud_humana"),
            ("eso no responde mi pregunta", "problema_no_resuelto"),
            ("sigo con el problema", "problema_no_resuelto"),
            ("me llegó roto mi pedido", "reclamo"),
            ("me cobraron de más por mi compra", "reclamo"),
            ("cuál es el horario?", "consulta_normal"),
            ("aceptan yape?", "consulta_normal"),
            ("esto ya me cansó y siento que no avanzamos", "problema_no_resuelto"),
        )
        with (
            patch.object(detector, "cargar_intenciones", return_value={}),
            patch.object(detector, "USAR_REGLAS_RAPIDAS", True),
            patch.object(detector, "USAR_IA_AMBIGUEDAD", False),
        ):
            for mensaje, esperado in casos:
                with self.subTest(mensaje=mensaje):
                    resultado = detector.detectar_intencion(mensaje)
                    self.assertEqual(resultado["intencion"], esperado)

    def test_reglas_personalizadas_se_conservan(self):
        personalizadas = {
            "solicitud_humana": {
                "frases": ["quiero contactar a un operador especializado"],
                "personas": [],
                "acciones": [],
            }
        }
        with (
            patch.object(
                detector, "cargar_intenciones", return_value=personalizadas
            ),
            patch.object(detector, "USAR_REGLAS_RAPIDAS", True),
            patch.object(detector, "USAR_IA_AMBIGUEDAD", False),
        ):
            resultado = detector.detectar_intencion(
                "quiero contactar a un operador especializado"
            )
            self.assertEqual(resultado["intencion"], "solicitud_humana")
            resultado = detector.detectar_intencion("necesito a alguien real")
            self.assertEqual(resultado["intencion"], "solicitud_humana")


if __name__ == "__main__":
    unittest.main(verbosity=2)
