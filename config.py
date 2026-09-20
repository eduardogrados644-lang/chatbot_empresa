import json
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent
RUTA_CONFIGURACION = RUTA_BASE / "configuracion"

RUTA_EMPRESA = RUTA_CONFIGURACION / "empresa.json"
RUTA_EMPLEADOS = RUTA_CONFIGURACION / "empleados.json"


CONFIGURACION_PREDETERMINADA = {
    "nombre_empresa": "Empresa Demo",
    "nombre_chatbot": "Asistente Virtual",
    "canal_principal": "whatsapp",
    "comando_salir": "salir",
    "utc_offset_horas": -5,
    "configuracion_automatica": {
        "activada": True,
        "actualizar_nombre_empresa": True,
        "actualizar_nombre_chatbot": True,
    },
    "mensajes": {
        "bienvenida": "Hola, ¿en qué puedo ayudarte?",
        "derivacion_nueva": (
            "Tu consulta fue enviada a un asistente."
        ),
        "derivacion_existente": (
            "Ya tienes una solicitud de atención abierta."
        ),
        "mensaje_pendiente": (
            "Tu mensaje fue agregado a la consulta."
        ),
        "mensaje_en_atencion": (
            "Tu mensaje fue enviado al asistente "
            "que está atendiendo tu consulta."
        ),
        "atencion_iniciada": (
            "Un asistente humano comenzó "
            "a atender tu consulta."
        ),
        "atencion_finalizada": (
            "La atención humana ha finalizado. "
            "Puedes volver a consultar al asistente."
        ),
    },
    "frases_derivacion": [
        "hablar con un asesor",
        "hablar con una persona",
        "hablar con un empleado",
        "atencion humana",
        "necesito un asesor",
        "necesito una persona",
    ],
}


EMPLEADOS_PREDETERMINADOS = [
    {
        "id": "empleado_001",
        "nombre": "Empleado Demo",
        "numero_whatsapp": "empleado_local",
        "activo": True,
    }
]


def guardar_json(ruta, datos):
    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with ruta.open(
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=4,
        )


def cargar_json(ruta, valor_predeterminado):
    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not ruta.exists():
        guardar_json(
            ruta,
            valor_predeterminado,
        )

    try:
        with ruta.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        datos = valor_predeterminado.copy()

    if not isinstance(datos, dict) and ruta == RUTA_EMPRESA:
        datos = valor_predeterminado.copy()

    if not isinstance(datos, list) and ruta == RUTA_EMPLEADOS:
        datos = valor_predeterminado.copy()

    return datos


CONFIGURACION = cargar_json(
    RUTA_EMPRESA,
    CONFIGURACION_PREDETERMINADA,
)

EMPLEADOS = cargar_json(
    RUTA_EMPLEADOS,
    EMPLEADOS_PREDETERMINADOS,
)


NOMBRE_EMPRESA = CONFIGURACION.get(
    "nombre_empresa",
    "Empresa Demo",
)

NOMBRE_CHATBOT = CONFIGURACION.get(
    "nombre_chatbot",
    "Asistente Virtual",
)

CANAL_PRINCIPAL = CONFIGURACION.get(
    "canal_principal",
    "whatsapp",
)

COMANDO_SALIR = CONFIGURACION.get(
    "comando_salir",
    "salir",
)

UTC_OFFSET_HORAS = CONFIGURACION.get(
    "utc_offset_horas",
    -5,
)

CONFIGURACION_AUTOMATICA = CONFIGURACION.get(
    "configuracion_automatica",
    {},
)


MENSAJES = CONFIGURACION.get(
    "mensajes",
    {},
)


MENSAJE_BIENVENIDA = MENSAJES.get(
    "bienvenida",
    CONFIGURACION.get(
        "mensaje_bienvenida",
        "Hola, ¿en qué puedo ayudarte?",
    ),
)

MENSAJE_DERIVACION_NUEVA = MENSAJES.get(
    "derivacion_nueva",
    "Tu consulta fue enviada a un asistente.",
)

MENSAJE_DERIVACION_EXISTENTE = MENSAJES.get(
    "derivacion_existente",
    "Ya tienes una solicitud de atención abierta.",
)

MENSAJE_PENDIENTE = MENSAJES.get(
    "mensaje_pendiente",
    "Tu mensaje fue agregado a la consulta.",
)

MENSAJE_EN_ATENCION = MENSAJES.get(
    "mensaje_en_atencion",
    (
        "Tu mensaje fue enviado al asistente "
        "que está atendiendo tu consulta."
    ),
)

MENSAJE_ATENCION_INICIADA = MENSAJES.get(
    "atencion_iniciada",
    (
        "Un asistente humano comenzó "
        "a atender tu consulta."
    ),
)

MENSAJE_ATENCION_FINALIZADA = MENSAJES.get(
    "atencion_finalizada",
    (
        "La atención humana ha finalizado. "
        "Puedes volver a consultar al asistente."
    ),
)


FRASES_DERIVACION = tuple(
    CONFIGURACION.get(
        "frases_derivacion",
        [],
    )
)


def buscar_empleado(numero_whatsapp):
    for empleado in EMPLEADOS:
        mismo_numero = (
            empleado.get("numero_whatsapp")
            == numero_whatsapp
        )

        empleado_activo = empleado.get(
            "activo",
            False,
        )

        if mismo_numero and empleado_activo:
            return empleado

    return None


def es_empleado_autorizado(numero_whatsapp):
    return buscar_empleado(
        numero_whatsapp
    ) is not None

def buscar_empleado_por_id(empleado_id):
    for empleado in EMPLEADOS:
        mismo_id = (
            empleado.get("id")
            == empleado_id
        )

        esta_activo = empleado.get(
            "activo",
            False,
        )

        if mismo_id and esta_activo:
            return empleado

    return None


def listar_empleados_activos():
    return [
        empleado
        for empleado in EMPLEADOS
        if empleado.get(
            "activo",
            False,
        )
    ]

MENSAJE_OFRECER_HUMANO = MENSAJES.get(
    "ofrecer_humano",
    (
        "Parece que no estoy logrando resolver "
        "tu consulta. ¿Deseas que un asistente "
        "humano continúe contigo? "
        "Responde sí o no."
    ),
)

MENSAJE_CONTINUAR_BOT = MENSAJES.get(
    "continuar_bot",
    (
        "De acuerdo, continuamos con "
        "el asistente virtual."
    ),
)
MENSAJE_OFRECER_HUMANO = MENSAJES.get(
    "ofrecer_humano",
    (
        "Parece que no estoy logrando "
        "resolver tu consulta. "
        "¿Deseas que un asistente humano "
        "continúe contigo?"
    ),
)

MENSAJE_CONFIRMACION_HUMANA_INVALIDA = (
    MENSAJES.get(
        "confirmacion_humana_invalida",
        (
            "Indícame si deseas continuar "
            "con un asistente humano "
            "respondiendo sí o no."
        ),
    )
)

MENSAJE_CONTINUAR_BOT = MENSAJES.get(
    "continuar_bot",
    (
        "De acuerdo, continuamos "
        "con el asistente virtual."
    ),
)

MENSAJE_REINTENTAR_CONSULTA = MENSAJES.get(
    "reintentar_consulta",
    (
        "Entiendo. Intenta explicarme tu consulta "
        "de otra forma para poder ayudarte mejor."
    ),
)