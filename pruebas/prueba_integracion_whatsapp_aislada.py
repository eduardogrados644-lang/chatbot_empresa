"""Pruebas del adaptador WhatsApp sin red ni datos empresariales.

Todas las funciones con efectos secundarios se sustituyen por mocks:
no crea casos, no envía mensajes reales y no modifica datos/.
"""

import unittest
from unittest.mock import patch

from canales import whatsapp as w


class PruebasWhatsappAisladas(unittest.TestCase):
    def test_01_consulta_cliente_sin_caso(self):
        with (
            patch.object(w, "es_empleado_autorizado", return_value=False),
            patch.object(w, "buscar_solicitud_abierta", side_effect=[None, None]),
            patch.object(w, "procesar_mensaje", return_value="Horario de prueba") as procesar,
        ):
            salidas = w.procesar_evento_whatsapp("cliente_ficticio", "horario")
        procesar.assert_called_once_with("horario", usuario_id="cliente_ficticio")
        self.assertEqual(salidas, [{
            "canal": "whatsapp",
            "destinatario_id": "cliente_ficticio",
            "mensaje": "Horario de prueba",
            "tipo": "respuesta_cliente",
        }])

    def test_02_caso_nuevo_notifica_a_empleado_con_numero(self):
        caso = {
            "id": 1,
            "categoria": "soporte",
            "resumen": "Consulta ficticia",
            "estado": "pendiente",
        }
        empleados = [
            {"numero_whatsapp": "empleado_demo_1"},
            {"numero_whatsapp": ""},
        ]
        with (
            patch.object(w, "es_empleado_autorizado", return_value=False),
            patch.object(w, "buscar_solicitud_abierta", side_effect=[None, caso]),
            patch.object(w, "procesar_mensaje", return_value="Caso creado"),
            patch.object(w, "obtener_codigo_caso", return_value="CASO-0001"),
            patch.object(w, "listar_empleados_activos", return_value=empleados),
        ):
            salidas = w.procesar_evento_whatsapp("cliente_ficticio", "quiero asesor")
        self.assertEqual(len(salidas), 2)
        self.assertEqual(salidas[0]["tipo"], "respuesta_cliente")
        self.assertEqual(salidas[1]["tipo"], "nuevo_caso_empleado")
        self.assertEqual(salidas[1]["destinatario_id"], "empleado_demo_1")
        self.assertIn("CASO-0001", salidas[1]["mensaje"])

    def test_03_caso_en_atencion_reenvia_mensaje_al_empleado_asignado(self):
        caso = {"estado": "en_atencion", "empleado_id": "emp_demo"}
        with (
            patch.object(w, "es_empleado_autorizado", return_value=False),
            patch.object(w, "buscar_solicitud_abierta", side_effect=[caso, caso]),
            patch.object(w, "procesar_mensaje", return_value="Registrado"),
            patch.object(
                w, "buscar_empleado_por_id",
                return_value={"numero_whatsapp": "empleado_demo_1"},
            ),
            patch.object(w, "obtener_codigo_caso", return_value="CASO-0002"),
        ):
            salidas = w.procesar_evento_whatsapp("cliente_ficticio", "más detalles")
        self.assertEqual(len(salidas), 2)
        self.assertEqual(salidas[1]["tipo"], "mensaje_para_empleado")
        self.assertEqual(salidas[1]["destinatario_id"], "empleado_demo_1")
        self.assertIn("más detalles", salidas[1]["mensaje"])

    def test_04_caso_pendiente_no_notifica_otra_vez(self):
        caso = {"estado": "pendiente", "empleado_id": None}
        with (
            patch.object(w, "es_empleado_autorizado", return_value=False),
            patch.object(w, "buscar_solicitud_abierta", side_effect=[caso, caso]),
            patch.object(w, "procesar_mensaje", return_value="Caso pendiente"),
            patch.object(w, "listar_empleados_activos") as empleados,
        ):
            salidas = w.procesar_evento_whatsapp("cliente_ficticio", "otra pregunta")
        self.assertEqual(len(salidas), 1)
        empleados.assert_not_called()

    def test_05_empleado_autorizado_recibe_respuesta_de_comando(self):
        with (
            patch.object(w, "es_empleado_autorizado", return_value=True),
            patch.object(
                w, "procesar_comando_empleado",
                return_value={"mensaje_empleado": "Casos pendientes", "enviar_usuario": False},
            ) as comando,
            patch.object(w, "procesar_mensaje_cliente") as cliente,
        ):
            salidas = w.procesar_evento_whatsapp("empleado_demo_1", "pendientes")
        comando.assert_called_once_with("pendientes", numero_empleado="empleado_demo_1")
        cliente.assert_not_called()
        self.assertEqual(len(salidas), 1)
        self.assertEqual(salidas[0]["tipo"], "respuesta_empleado")

    def test_06_empleado_autorizado_envia_respuesta_al_cliente(self):
        resultado = {
            "mensaje_empleado": "Enviado",
            "enviar_usuario": True,
            "usuario_id": "cliente_ficticio",
            "mensaje_usuario": "Respuesta ficticia del empleado",
        }
        with (
            patch.object(w, "es_empleado_autorizado", return_value=True),
            patch.object(w, "procesar_comando_empleado", return_value=resultado),
        ):
            salidas = w.procesar_evento_whatsapp("empleado_demo_1", "respuesta")
        self.assertEqual(len(salidas), 2)
        self.assertEqual(salidas[1]["destinatario_id"], "cliente_ficticio")
        self.assertEqual(salidas[1]["tipo"], "mensaje_cliente")

    def test_07_no_autorizado_no_puede_usar_comandos_de_empleado(self):
        with (
            patch.object(w, "es_empleado_autorizado", return_value=False),
            patch.object(
                w, "procesar_mensaje_cliente",
                return_value=[w.crear_salida("desconocido", "Tratado como cliente", "respuesta_cliente")],
            ) as cliente,
            patch.object(w, "procesar_comando_empleado") as comando,
        ):
            salidas = w.procesar_evento_whatsapp("desconocido", "pendientes")
        cliente.assert_called_once_with("desconocido", "pendientes")
        comando.assert_not_called()
        self.assertEqual(salidas[0]["tipo"], "respuesta_cliente")

    def test_08_sin_empleado_asignado_no_reenvia_mensajes(self):
        caso = {"estado": "en_atencion", "empleado_id": None}
        with (
            patch.object(w, "es_empleado_autorizado", return_value=False),
            patch.object(w, "buscar_solicitud_abierta", side_effect=[caso, caso]),
            patch.object(w, "procesar_mensaje", return_value="Registrado"),
            patch.object(w, "buscar_empleado_por_id") as buscar,
        ):
            salidas = w.procesar_evento_whatsapp("cliente_ficticio", "hola")
        self.assertEqual(len(salidas), 1)
        buscar.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
