
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

# ==========================================
# RUTA DEL PROYECTO
# ==========================================

RUTA_PROYECTO = Path(__file__).resolve().parent.parent

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RUTA_PROYECTO))

import gestion_empleados as g

# ==========================================
# DATOS FICTICIOS
# ==========================================

def crear_caso_prueba(
    estado="en_atencion",
    empleado_id="empleado_B",
):
    return {
        "id": 23,
        "codigo": "CASO-00023",
        "usuario_id": "cliente_ficticio",
        "pregunta_inicial": "Consulta de prueba",
        "categoria": "general",
        "intencion": "consulta_normal",
        "motivo": "Atencion humana",
        "origen_deteccion": "sistema",
        "confianza": 1.0,
        "resumen": "Caso ficticio",
        "estado": estado,
        "empleado_id": empleado_id,
        "mensajes": [
            {
                "origen": "usuario",
                "texto": "CONTENIDO_PRIVADO_DE_PRUEBA",
                "fecha": "2026-01-01 10:00:00",
            }
        ],
    }


# ==========================================
# PRUEBAS DE SEGURIDAD
# ==========================================

class PruebasGestionEmpleados(unittest.TestCase):

    def test_01_proteger_conversacion_ajena(self):
        caso = crear_caso_prueba()

        with (
            patch.object(
                g,
                "buscar_empleado",
                return_value={"id": "empleado_A"},
            ),
            patch.object(
                g,
                "obtener_cierre_pendiente",
                return_value=None,
            ),
            patch.object(
                g,
                "obtener_consulta_pendiente",
                return_value=caso,
            ),
        ):
            resultado = g.procesar_comando_empleado(
                "ver 23",
                "numero_ficticio",
            )

        self.assertNotIn(
            "CONTENIDO_PRIVADO_DE_PRUEBA",
            resultado["mensaje_empleado"],
            "Un empleado pudo leer una conversacion ajena.",
        )

    def test_02_evitar_asignacion_incorrecta(self):
        caso_pendiente = crear_caso_prueba(
            estado="pendiente",
            empleado_id=None,
        )

        caso_tomado_por_otro = crear_caso_prueba(
            estado="en_atencion",
            empleado_id="empleado_B",
        )

        with (
            patch.object(
                g,
                "obtener_consulta_pendiente",
                return_value=caso_pendiente,
            ),
            patch.object(
                g,
                "obtener_casos_empleado",
                return_value=[],
            ),
            patch.object(
                g,
                "tomar_consulta",
                return_value=caso_tomado_por_otro,
            ),
            patch.object(
                g,
                "establecer_caso_activo",
            ) as activar,
            patch.object(
                g,
                "desactivar_seleccion",
            ),
        ):
            resultado = g.seleccionar_caso(
                23,
                "empleado_A",
            )

        activar.assert_not_called()

        self.assertFalse(
            resultado["enviar_usuario"],
            "Se notifico una asignacion incorrecta.",
        )

    def test_03_empleado_puede_ver_su_caso(self):
        caso = crear_caso_prueba(
            empleado_id="empleado_A",
        )

        with (
            patch.object(
                g,
                "buscar_empleado",
                return_value={"id": "empleado_A"},
            ),
            patch.object(
                g,
                "obtener_cierre_pendiente",
                return_value=None,
            ),
            patch.object(
                g,
                "obtener_consulta_pendiente",
                return_value=caso,
            ),
        ):
            resultado = g.procesar_comando_empleado(
                "ver 23",
                "numero_ficticio",
            )

        self.assertIn(
            "CONTENIDO_PRIVADO_DE_PRUEBA",
            resultado["mensaje_empleado"],
            "El empleado no puede consultar su caso.",
        )

    def test_04_conservar_confirmacion_si_falla_cierre(self):
        with (
            patch.object(
                g,
                "obtener_cierre_pendiente",
                return_value=23,
            ),
            patch.object(
                g,
                "resolver_consulta",
                return_value=None,
            ),
            patch.object(
                g,
                "cancelar_cierre",
            ) as cancelar,
        ):
            resultado = g.procesar_confirmacion_cierre(
                "si",
                "empleado_A",
            )

        cancelar.assert_not_called()

        self.assertFalse(
            resultado["enviar_usuario"],
        )

    def test_05_bloquear_respuesta_no_autorizada(self):
        with patch.object(
            g,
            "agregar_mensaje_empleado",
            return_value=None,
        ):
            resultado = g.responder_caso(
                23,
                "empleado_A",
                "Mensaje ficticio",
            )

        self.assertFalse(
            resultado["enviar_usuario"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
