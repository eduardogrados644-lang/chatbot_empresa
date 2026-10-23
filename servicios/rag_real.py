import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

from servicios.versionado_rag import leer_coleccion_activa

RUTA_BASE = (

    Path(__file__)

    .resolve()

    .parent

    .parent

)



RUTA_CHROMA = (

    RUTA_BASE

    / "chroma_db"

)



NOMBRE_COLECCION = "empresa_kb"



MODELO_EMBEDDINGS = (

    "sentence-transformers/"

    "paraphrase-multilingual-MiniLM-L12-v2"

)



CANDIDATOS_INICIALES = 30



MAX_RESULTADOS_FINALES = 3

MAX_RESULTADOS_MULTI = 4



PUNTAJE_MINIMO = 0.30

PUNTAJE_MINIMO_SIN_TEMA = 0.46



DISTANCIA_MAXIMA_SEGURIDAD = 0.90



PESO_SEMANTICO = 0.40

PESO_LEXICO = 0.60



BONIFICACION_CATEGORIA = 0.10

BONIFICACION_TEMA = 0.08

BONIFICACION_OBJETO_TOPIC = 0.12

BONIFICACION_IDENTIFICADOR = 0.20


# Solo reordena documentos ya aceptados por los filtros de seguridad.
BONIFICACION_FUENTE_ESPECIFICA = 0.11

TEMAS_FUENTE_ESPECIFICA = frozenset({
    "recojo",
    "seguridad_electronica",
    "soporte_in_situ",
    "soporte_remoto",
})



PENALIZACION_REGLA = 0.12



UMBRAL_SIMILITUD_PALABRA = 0.84

UMBRAL_TEMA_APROXIMADO = 0.84



RELACION_MINIMA_RESULTADO_SECUNDARIO = 0.78





PALABRAS_IGNORADAS = {

    "a",

    "al",

    "algo",

    "algun",

    "alguna",

    "algunos",

    "algunas",

    "como",

    "con",

    "cual",

    "cuales",

    "cuando",

    "cuanto",

    "de",

    "del",

    "donde",

    "el",

    "en",

    "es",

    "esta",

    "estan",

    "esto",

    "funciona",

    "hay",

    "la",

    "las",

    "lo",

    "los",

    "me",

    "mi",

    "para",

    "por",

    "puedo",

    "que",

    "se",

    "su",

    "sus",

    "un",

    "una",

    "unos",

    "unas",

    "y",

}





TOKENS_CORTOS_VALIDOS = {

    "ti",

    "it",

}





GRUPOS_EQUIVALENTES = {

    "precio": {

        "precio",

        "precios",

        "cuesta",

        "cuestan",

        "costo",

        "costos",

        "sale",

        "vale",

        "valen",

    },

    "recojo": {

        "recojo",

        "recoger",

        "recoge",

        "recogen",

        "recogida",

        "retiro",

        "retirar",

        "recojer",

    },

    "ubicacion": {

        "ubicacion",

        "ubicaciones",

        "ubicado",

        "ubicada",

        "ubicados",

        "ubicadas",

        "ubican",

        "direccion",

        "direcciones",

        "sede",

        "sedes",

        "lugar",

        "tienda",

        "local",

    },

    "helpdesk": {

        "help",

        "desk",

        "helpdesk",

        "mesa",

    },

    "envio": {

        "delivery",

        "deliverys",

        "despacho",

        "despachos",

        "domicilio",

        "entrega",

        "entregas",

        "entregan",

        "entregar",

        "enviar",

        "envian",

        "envio",

        "envios",

        "mandan",

        "mandar",

    },

    "pago": {

        "abonar",

        "paga",

        "pagar",

        "pagarles",

        "pago",

        "pagos",

        "tarjeta",

        "tarjetas",

        "transferencia",

        "transferencias",

    },

    "producto": {

        "articulo",

        "articulos",

        "comercializa",

        "comercializan",

        "maneja",

        "manejan",

        "manejar",

        "manejo",

        "producto",

        "productos",

        "vende",

        "venden",

        "vender",

        "venta",

    },

    "marca": {

        "fabricante",

        "fabricantes",

        "marca",

        "marcas",

    },

    "contacto": {

        "comunicar",

        "comunicarme",

        "comunico",

        "contactar",

        "contactarlos",

        "contacto",

        "correo",

        "telefono",

        "whatsapp",

        "wsp",

    },

    "garantia": {

        "cobertura",

        "garantia",

        "garantias",

        "respaldo",

    },

    "plan": {

        "paquete",

        "paquetes",

        "plan",

        "planes",

        "plam",

    },

    "emprendedor": {

        "emprendedor",

        "emprendedores",

        "emprendimiento",

        "emprendedro",

    },

    "microempresa": {

        "micro",

        "microempresa",

        "microempresas",

    },

    "reparacion": {

        "arreglar",

        "reparacion",

        "reparar",

        "reparan",

    },

    "servicio": {

        "asistencia",

        "servicio",

        "servicios",

        "soporte",

    },

}





PATRONES_TEMA = {

    "recojo": {

        "recojo",

        "recoger",

        "recogida",

        "retiro",

        "retirar",

        "recojer",

        "personalmente",

        "pasar a recoger",

    },

    "ubicacion": {

        "ubicacion",

        "ubicado",

        "ubicados",

        "direccion",

        "sede",

        "sedes",

        "tienda",

        "tienda principal",

        "local",

        "local principal",

        "donde estan",

        "en que lugar",

        "encontrarlos",

    },

    "contacto": {

        "contacto",

        "contactar",

        "contactarlos",

        "comunicarme",

        "comunicar",

        "telefono",

        "whatsapp",

        "wsp",

        "correo",

        "datos para comunicarme",

    },

    "identidad": {

        "giro",

        "actividad",

        "a que se dedica",

        "tipo de negocio",

        "giro del negocio",

        "quienes son",
        "que hace la empresa",

    },

    "compra": {

        "compra",

        "comprar",

        "comprarlo",

        "adquirir",

        "proceso de compra",

    },

    "pago": {

        "pago",

        "pagos",

        "pagar",

        "pagarles",

        "abonar",

        "formas de pago",

        "forma de pago",

        "metodos de pago",

        "metodo de pago",

        "maneras de pagar",

    },

    "envio": {

        "envio",

        "envios",

        "enviar",

        "delivery",

        "deliverys",

        "domicilio",

        "despacho",

        "entrega",

        "entregar",

        "mandar",

    },

    "garantia": {

        "garantia",

        "garantias",

        "cobertura",

        "respaldo",

    },

    "plan": {

        "plan",

        "planes",

        "plam",

        "paquete",

        "paquetes",

    },

    "producto": {

        "producto",

        "productos",

        "articulo",

        "articulos",

        "catalogo",

        "comercializan",

        "comercializa",

    },

    "marcas": {

        "marca",

        "marcas",

        "fabricante",

        "fabricantes",

    },

    "ciberseguridad": {

        "ciberseguridad",

        "seguridad informatica",

        "seguridad digital",

    },

    "helpdesk": {

        "help desk",

        "helpdesk",

        "mesa de ayuda",

        "incidencias tecnicas",

    },

    "hardware": {

        "hardware",

        "ingenieria de hardware",

        "componentes fisicos",

    },

    "recuperacion_datos": {

        "recuperacion de datos",

        "recuperar datos",

        "recuperar archivos",

        "archivos perdidos",

        "datos perdidos",

    },

    "redes": {

        "red",

        "redes",

        "infraestructura de red",

        "redes y comunicaciones",

        "comunicaciones",

    },

    "seguridad_electronica": {

        "seguridad electronica",

    },

    "soporte_in_situ": {

        "in situ",

        "presencial",

        "presencialmente",

        "soporte presencial",

    },

    "soporte_remoto": {

        "remoto",

        "remota",

        "a distancia",

        "sin ir fisicamente",

    },

    "soporte_ti": {

        "soporte ti",

        "soport ti",

        "soporte it",

        "sistemas informaticos",

    },

    "precio": {

        "precio",

        "precios",

        "cuesta",

        "cuestan",

        "costo",

        "costos",

    },

    "servicio": {

        "servicio",

        "servicios",

    },

}





EXPANSIONES_TEMA = {

    "recojo": (

        "recojo recoger retiro pedido "

        "recoger compra"

    ),

    "ubicacion": (

        "ubicacion direccion sede local tienda "

        "tienda principal donde se encuentra"

    ),

    "contacto": (

        "contacto telefono whatsapp "

        "correo comunicacion"

    ),

    "identidad": (

        "identidad empresa giro actividad "

        "negocio a que se dedica"

    ),

    "compra": (

        "proceso de compra comprar "

        "pedido pasos compra"

    ),

    "pago": (

        "formas de pago pagar tarjeta "

        "transferencia banco"

    ),

    "envio": (

        "envios entrega delivery despacho "

        "domicilio pedido"

    ),

    "garantia": (

        "garantia cobertura respaldo "

        "producto problemas"

    ),

    "plan": (

        "plan paquete precio incluye"

    ),

    "producto": (

        "productos categorias catalogo "

        "articulos comercializados"

    ),

    "marcas": (

        "marcas fabricantes disponibilidad "

        "productos"

    ),

    "ciberseguridad": (

        "ciberseguridad seguridad informatica "

        "proteccion sistemas"

    ),

    "helpdesk": (

        "help desk mesa de ayuda "

        "incidencias tecnicas"

    ),

    "hardware": (

        "ingenieria hardware "

        "componentes fisicos"

    ),

    "recuperacion_datos": (

        "recuperacion de datos "

        "recuperar archivos datos perdidos"

    ),

    "redes": (

        "redes comunicaciones "

        "infraestructura de red"

    ),

    "impresoras": (

        "reparacion impresoras "

        "mantenimiento impresora"

    ),

    "seguridad_electronica": (

        "seguridad electronica "

        "instalacion sistemas seguridad"

    ),

    "soporte_in_situ": (

        "soporte in situ presencial "

        "tecnico presencial"

    ),

    "soporte_remoto": (

        "soporte remoto asistencia "

        "a distancia"

    ),

    "soporte_ti": (

        "soporte ti sistemas informaticos "

        "asistencia tecnologica"

    ),

    "precio": (

        "precio costo valor"

    ),

    "servicio": (

        "servicios soporte asistencia"

    ),

}





CATEGORIAS_POR_TEMA = {

    "recojo": {

        "logistica",

    },

    "ubicacion": {

        "empresa",

    },

    "contacto": {

        "empresa",

    },

    "identidad": {

        "empresa",

    },

    "compra": {

        "comercial",

    },

    "pago": {

        "comercial",

    },

    "envio": {

        "logistica",

    },

    "garantia": {

        "politicas",

    },

    "plan": {

        "planes",

    },

    "producto": {

        "productos",

    },

    "marcas": {

        "productos",

    },

    "ciberseguridad": {

        "servicios",

    },

    "helpdesk": {

        "servicios",

    },

    "hardware": {

        "servicios",

    },

    "recuperacion_datos": {

        "servicios",

    },

    "redes": {

        "servicios",

    },

    "impresoras": {

        "servicios",

    },

    "seguridad_electronica": {

        "servicios",

    },

    "soporte_in_situ": {

        "servicios",

    },

    "soporte_remoto": {

        "servicios",

    },

    "soporte_ti": {

        "servicios",

    },

    "precio": set(),

    "servicio": {

        "servicios",

    },

}





PRIORIDAD_TEMAS = (

    "soporte_in_situ",

    "soporte_remoto",

    "soporte_ti",

    "seguridad_electronica",

    "ciberseguridad",

    "helpdesk",

    "recuperacion_datos",

    "impresoras",

    "hardware",

    "redes",

    "recojo",

    "ubicacion",

    "contacto",

    "garantia",

    "marcas",

    "producto",

    "plan",

    "pago",

    "envio",

    "compra",

    "identidad",

    "precio",

    "servicio",

)





TEMAS_CON_OBJETO = {

    "precio",

    "plan",

}





TOKENS_GENERICOS = {

    "actual",

    "actuales",

    "aceptan",

    "algo",

    "dan",

    "dame",

    "empresa",

    "hacer",

    "hacen",

    "hoy",

    "informacion",

    "incluye",

    "incluyen",

    "necesito",

    "ofrecen",

    "pago",

    "plan",

    "precio",

    "pueden",

    "puede",

    "quiero",

    "realizan",

    "realizar",

    "servicio",

    "tiene",

    "tienen",

    "trabajan",

    "uso",

    "ustedes",

}





MARCADORES_MULTI_INTENCION = (

    " y ",

    " tambien ",

    " ademas ",

    " aparte ",

    " junto con ",

)



EXPANSIONES_CONTACTO = {

    "correo": (

        "correo email contacto escribir"

    ),

    "telefono": (

        "telefono numero contacto llamar"

    ),

    "whatsapp": (

        "whatsapp wsp contacto numero"

    ),

    "sitio_web": (

        "sitio web pagina web website url"

    ),

    "soporte_numero": (

        "soporte telefono numero contacto"

    ),

    "soporte_horario": (

        "soporte 24 horas 24 7 consultas dudas"

    ),

    "soporte": (

        "soporte contacto consultas dudas"

    ),

}


PATRON_NUMERO_CONTACTO = re.compile(

    r"(?<!\d)(?:\+?\d[\d\s().-]{5,}\d)(?!\d)"

)



PATRONES_DINAMICOS = (

    re.compile(

        r"\bstock\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bexistencias?\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bprecio\s+actual\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bprecio\s+(?:de\s+)?hoy\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bprecio\s+ahora\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bdisponibilidad\s+actual\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bdisponible\s+(?:hoy|ahora)\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bcuanto\s+cuesta\b.*\b(?:hoy|ahora)\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bestado\s+(?:de|del)\s+"

        r"(?:mi\s+)?pedido\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bdonde\s+esta\s+"

        r"(?:mi\s+)?pedido\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bseguimiento\s+(?:de|del)\s+"

        r"(?:mi\s+)?pedido\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\btracking\b",

        re.IGNORECASE,

    ),

    re.compile(

        r"\bpedido\s+\d{4,}\b",

        re.IGNORECASE,

    ),

)





PATRON_IDENTIFICADOR = re.compile(

    r"\b"

    r"(?=[A-Z0-9_-]{4,}\b)"

    r"(?=[A-Z0-9_-]*[A-Z])"

    r"(?=[A-Z0-9_-]*\d)"

    r"[A-Z0-9]+"

    r"(?:[-_][A-Z0-9]+)*"

    r"\b",

    re.IGNORECASE,

)





def normalizar_texto(texto):

    texto = unicodedata.normalize(

        "NFD",

        texto.lower(),

    )



    texto = "".join(

        caracter

        for caracter in texto

        if unicodedata.category(

            caracter

        ) != "Mn"

    )



    texto = re.sub(

        r"[^a-z0-9\s]",

        " ",

        texto,

    )



    return re.sub(

        r"\s+",

        " ",

        texto,

    ).strip()





def obtener_tokens_crudos(texto):

    texto = normalizar_texto(

        texto

    )



    return set(

        texto.split()

    )





def normalizar_identificador(

    identificador,

):

    identificador = (

        identificador

        .lower()

    )



    return re.sub(

        r"[^a-z0-9]",

        "",

        identificador,

    )





def extraer_identificadores(

    texto,

):

    identificadores = set()



    for coincidencia in (

        PATRON_IDENTIFICADOR.finditer(

            texto

        )

    ):

        identificador = (

            normalizar_identificador(

                coincidencia.group(0)

            )

        )



        if identificador:

            identificadores.add(

                identificador

            )



    return identificadores





def construir_texto_candidato(

    documento,

    metadata,

):

    return "\n".join(

        (

            str(

                metadata.get(

                    "source",

                    "",

                )

            ),

            str(

                metadata.get(

                    "category",

                    "",

                )

            ),

            str(

                metadata.get(

                    "topic",

                    "",

                )

            ),

            str(

                metadata.get(

                    "section",

                    "",

                )

            ),

            str(documento),

        )

    )





def candidato_contiene_identificador(

    identificadores_pregunta,

    texto_candidato,

):

    if not identificadores_pregunta:

        return True



    identificadores_candidato = (

        extraer_identificadores(

            texto_candidato

        )

    )



    return bool(

        identificadores_pregunta

        & identificadores_candidato

    )





def obtener_equivalente(palabra):

    for equivalente, variantes in (

        GRUPOS_EQUIVALENTES.items()

    ):

        if palabra in variantes:

            return equivalente



    return palabra





def tokenizar(texto):

    texto = normalizar_texto(

        texto

    )



    tokens = set()



    for palabra in texto.split():

        if palabra in PALABRAS_IGNORADAS:

            continue



        if (

            len(palabra) <= 2

            and palabra

            not in TOKENS_CORTOS_VALIDOS

        ):

            continue



        tokens.add(

            obtener_equivalente(

                palabra

            )

        )



    return tokens





def similitud_palabras(

    palabra_a,

    palabra_b,

):

    if palabra_a == palabra_b:

        return 1.0



    return SequenceMatcher(

        None,

        palabra_a,

        palabra_b,

    ).ratio()





def palabra_aproximada(

    palabra,

    opciones,

):

    for opcion in opciones:

        if palabra == opcion:

            return True



        if (

            len(palabra) < 5

            or len(opcion) < 5

        ):

            continue



        similitud = similitud_palabras(

            palabra,

            opcion,

        )



        if (

            similitud

            >= UMBRAL_TEMA_APROXIMADO

        ):

            return True



    return False





def contiene_palabra_aproximada(

    tokens,

    opciones,

):

    return any(

        palabra_aproximada(

            token,

            opciones,

        )

        for token in tokens

    )





def coincide_patron_tema(

    texto,

    tokens,

    patron,

):

    patron = normalizar_texto(

        patron

    )



    if " " in patron:

        return patron in texto



    return contiene_palabra_aproximada(

        tokens,

        {

            patron,

        },

    )





def detectar_subtema_contacto(

    pregunta,

):

    texto = normalizar_texto(

        pregunta

    )



    if "soporte" in texto:

        if any(

            marcador in texto

            for marcador in (

                "numero",

                "telefono",

            )

        ):

            return "soporte_numero"



        if any(

            marcador in texto

            for marcador in (

                "24 horas",

                "24 7",

                "24h",

            )

        ):

            return "soporte_horario"



        return "soporte"



    if any(

        marcador in texto

        for marcador in (

            "correo",

            "email",

            "e mail",

        )

    ):

        return "correo"



    if any(

        marcador in texto

        for marcador in (

            "whatsapp",

            "wsp",

        )

    ):

        return "whatsapp"



    if any(

        marcador in texto

        for marcador in (

            "sitio web",

            "pagina web",

            "website",

        )

    ):

        return "sitio_web"



    if (

        "telefono" in texto

        or "numero de telefono" in texto

    ):

        return "telefono"



    return None



def candidato_corresponde_subtema_contacto(

    documento,

    metadata,

    subtema,

):

    seccion = str(

        metadata.get(

            "section",

            "",

        )

    )



    texto = normalizar_texto(

        f"{seccion} {documento}"

    )



    if subtema == "correo":

        return (

            "correo" in texto

            or "email" in texto

            or "@" in str(documento)

        )



    if subtema == "telefono":

        return "telefono" in texto



    if subtema == "whatsapp":

        return (

            "whatsapp" in texto

            or "wsp" in texto

        )



    if subtema == "sitio_web":

        documento_minusculas = str(

            documento

        ).lower()



        return (

            "sitio web" in texto

            or "pagina web" in texto

            or "http://" in documento_minusculas

            or "https://" in documento_minusculas

        )



    if subtema == "soporte_numero":

        return (

            "soporte" in texto

            and PATRON_NUMERO_CONTACTO.search(

                str(documento)

            )

            is not None

        )



    if subtema == "soporte_horario":

        return (

            "soporte" in texto

            and (

                "24 7" in texto

                or "24 horas" in texto

                or "24h" in texto

            )

        )



    if subtema == "soporte":

        return "soporte" in texto



    return True



def detectar_temas(

    pregunta,

):

    texto = normalizar_texto(

        pregunta

    )



    tokens = obtener_tokens_crudos(

        pregunta

    )



    detectados = set()



    if detectar_subtema_contacto(

        pregunta

    ) is not None:

        detectados.add(

            "contacto"

        )



    for tema, patrones in (

        PATRONES_TEMA.items()

    ):

        for patron in patrones:

            if coincide_patron_tema(

                texto,

                tokens,

                patron,

            ):

                detectados.add(

                    tema

                )



                break



    tiene_impresora = (

        contiene_palabra_aproximada(

            tokens,

            {

                "impresora",

                "impresoras",

            },

        )

    )



    tiene_reparacion = (

        contiene_palabra_aproximada(

            tokens,

            {

                "arreglar",

                "falla",

                "fallando",

                "mantenimiento",

                "reparacion",

                "reparan",

                "reparar",

            },

        )

    )



    if (

        tiene_impresora

        and tiene_reparacion

    ):

        detectados.add(

            "impresoras"

        )



    tiene_proteccion = (

        contiene_palabra_aproximada(

            tokens,

            {

                "proteger",

                "proteccion",

            },

        )

    )



    tiene_sistemas = (

        contiene_palabra_aproximada(

            tokens,

            {

                "sistema",

                "sistemas",

            },

        )

    )



    if (

        tiene_proteccion

        and tiene_sistemas

    ):

        detectados.add(

            "ciberseguridad"

        )



    tiene_recuperar = (

        contiene_palabra_aproximada(

            tokens,

            {

                "recuperar",

                "recuperan",

                "recuperacion",

            },

        )

    )



    tiene_datos_archivos = (

        contiene_palabra_aproximada(

            tokens,

            {

                "archivo",

                "archivos",

                "dato",

                "datos",

            },

        )

    )



    if (

        tiene_recuperar

        and tiene_datos_archivos

    ):

        detectados.add(

            "recuperacion_datos"

        )



    if (

        "sin ir fisicamente"

        in texto

    ):

        detectados.add(

            "soporte_remoto"

        )



    tiene_presencial = (

        contiene_palabra_aproximada(

            tokens,

            {

                "presencial",

                "presencialmente",

            },

        )

    )



    if tiene_presencial:

        detectados.add(

            "soporte_in_situ"

        )



    tiene_informatico = (

        contiene_palabra_aproximada(

            tokens,

            {

                "informatico",

                "informaticos",

            },

        )

    )



    tiene_asistencia = (

        contiene_palabra_aproximada(

            tokens,

            {

                "asistencia",

                "soporte",

            },

        )

    )



    if (

        tiene_informatico

        and tiene_asistencia

    ):

        detectados.add(

            "soporte_ti"

        )



    tiene_personal = (

        contiene_palabra_aproximada(

            tokens,

            {

                "personal",

            },

        )

    )



    tiene_opcion_uso = (

        contiene_palabra_aproximada(

            tokens,

            {

                "opcion",

                "uso",

            },

        )

    )



    if (

        tiene_personal

        and tiene_opcion_uso

    ):

        detectados.add(

            "plan"

        )



    ordenados = [

        tema

        for tema in PRIORIDAD_TEMAS

        if tema in detectados

    ]

    # Una pregunta por los pasos para comprar no solicita un catálogo.
    if (
        "compra" in detectados
        and "producto" in detectados
        and tokens.intersection({
            "pasos", "proceso", "procedimiento", "como"
        })
    ):
        ordenados.remove("compra")
        ordenados.insert(0, "compra")

    return ordenados





def detectar_tema(

    pregunta,

):

    temas = detectar_temas(

        pregunta

    )



    if not temas:

        return None



    return temas[0]





def es_multi_intencion(

    pregunta,

    temas,

):

    if len(temas) < 2:

        return False



    texto = (

        f" {normalizar_texto(pregunta)} "

    )



    return any(

        marcador in texto

        for marcador

        in MARCADORES_MULTI_INTENCION

    )





def es_consulta_dinamica(

    pregunta,

):

    texto = normalizar_texto(

        pregunta

    )



    return any(

        patron.search(

            texto

        )

        is not None

        for patron

        in PATRONES_DINAMICOS

    )





def expandir_consulta(

    pregunta,

    tema,

):

    if tema is None:

        return pregunta

    # Evita que la palabra adicional "compra" desvíe las consultas
    # sobre el recojo de un pedido o producto concreto.
    if tema == "recojo" and re.search(
        r"\b(?:pedido|pedidos|producto|productos)\b",
        normalizar_texto(pregunta),
    ):
        return pregunta



    if tema == "contacto":

        subtema = detectar_subtema_contacto(

            pregunta

        )



        if subtema is not None:

            expansion = (

                EXPANSIONES_CONTACTO.get(

                    subtema,

                    "",

                )

            )

        else:

            expansion = (

                EXPANSIONES_TEMA.get(

                    tema,

                    "",

                )

            )

    else:

        expansion = (

            EXPANSIONES_TEMA.get(

                tema,

                "",

            )

        )



    if not expansion:

        return pregunta



    return (

        f"{pregunta} {expansion}"

    )





def mejor_similitud(

    token,

    tokens_texto,

):

    mejor = 0.0



    for token_texto in tokens_texto:

        similitud = similitud_palabras(

            token,

            token_texto,

        )



        mejor = max(

            mejor,

            similitud,

        )



    return mejor





def calcular_puntaje_lexico(

    pregunta,

    texto,

):

    tokens_pregunta = tokenizar(

        pregunta

    )



    tokens_texto = tokenizar(

        texto

    )



    if not tokens_pregunta:

        return 0.0



    if not tokens_texto:

        return 0.0



    coincidencias = []



    for token in tokens_pregunta:

        mejor = mejor_similitud(

            token,

            tokens_texto,

        )



        if (

            mejor

            >= UMBRAL_SIMILITUD_PALABRA

        ):

            coincidencias.append(

                mejor

            )

        else:

            coincidencias.append(

                0.0

            )



    return (

        sum(coincidencias)

        / len(coincidencias)

    )





def calcular_puntaje_semantico(

    distancia,

):

    puntaje = 1.0 - distancia



    return max(

        0.0,

        min(

            1.0,

            puntaje,

        ),

    )





def obtener_categoria_metadata(

    metadata,

):

    categoria = metadata.get(

        "category",

        "",

    )



    if categoria:

        return categoria



    tipo_antiguo = metadata.get(

        "chunk_type",

        "",

    )



    conversion = {

        "compras_pagos": "comercial",

        "envios": "logistica",

        "garantia": "politicas",

        "plan": "planes",

        "productos": "productos",

        "contacto": "empresa",

        "empresa": "empresa",

        "servicio": "servicios",

        "faq": "faq",

    }



    return conversion.get(

        tipo_antiguo,

        tipo_antiguo,

    )





def obtener_tema_metadata(

    metadata,

):

    tema = metadata.get(

        "topic",

        "",

    )



    if tema:

        return tema



    fuente = metadata.get(

        "source",

        "",

    )



    if fuente:

        ruta = Path(

            fuente

        )



        return (

            ruta.stem

            .lower()

            .replace(

                " ",

                "_",

            )

        )



    return ""





def obtener_objetos_especificos(

    pregunta,

    tema,

):

    if tema not in TEMAS_CON_OBJETO:

        return set()



    tokens = tokenizar(

        pregunta

    )



    objetos = set()



    for token in tokens:

        if token in TOKENS_GENERICOS:

            continue



        if token == tema:

            continue



        objetos.add(

            token

        )



    return objetos





def objeto_presente(

    objetos,

    texto,

):

    if not objetos:

        return True



    tokens_texto = tokenizar(

        texto

    )



    for objeto in objetos:

        similitud = mejor_similitud(

            objeto,

            tokens_texto,

        )



        if (

            similitud

            >= UMBRAL_SIMILITUD_PALABRA

        ):

            return True



    return False





def calcular_ajuste_categoria(

    tema,

    metadata,

):

    if tema is None:

        return 0.0



    categoria = (

        obtener_categoria_metadata(

            metadata

        )

    )



    categorias_validas = (

        CATEGORIAS_POR_TEMA.get(

            tema,

            set(),

        )

    )



    if categoria in categorias_validas:

        return BONIFICACION_CATEGORIA



    return 0.0





def calcular_ajuste_topic(

    pregunta,

    metadata,

):

    topic = obtener_tema_metadata(

        metadata

    )



    if not topic:

        return 0.0



    pregunta_tokens = tokenizar(

        pregunta

    )



    topic_tokens = tokenizar(

        topic.replace(

            "_",

            " ",

        )

    )



    if not pregunta_tokens:

        return 0.0



    if not topic_tokens:

        return 0.0



    mejor = 0.0



    for token_pregunta in pregunta_tokens:

        for token_topic in topic_tokens:

            similitud = similitud_palabras(

                token_pregunta,

                token_topic,

            )



            mejor = max(

                mejor,

                similitud,

            )



    if (

        mejor

        >= UMBRAL_SIMILITUD_PALABRA

    ):

        return BONIFICACION_TEMA



    return 0.0





def calcular_ajuste_objeto_topic(

    objetos,

    metadata,

):

    if not objetos:

        return 0.0



    topic = obtener_tema_metadata(

        metadata

    )



    if not topic:

        return 0.0



    topic_tokens = tokenizar(

        topic.replace(

            "_",

            " ",

        )

    )



    if not topic_tokens:

        return 0.0



    for objeto in objetos:

        similitud = mejor_similitud(

            objeto,

            topic_tokens,

        )



        if (

            similitud

            >= UMBRAL_SIMILITUD_PALABRA

        ):

            return (

                BONIFICACION_OBJETO_TOPIC

            )



    return 0.0





def calcular_puntaje_hibrido(

    pregunta,

    documento,

    metadata,

    distancia,

    tema,

    objetos,

):

    seccion = metadata.get(

        "section",

        "",

    )



    categoria = (

        obtener_categoria_metadata(

            metadata

        )

    )



    topic = obtener_tema_metadata(

        metadata

    )



    texto_completo = (

        f"{seccion}\n"

        f"{categoria}\n"

        f"{topic}\n"

        f"{documento}"

    )



    puntaje_semantico = (

        calcular_puntaje_semantico(

            distancia

        )

    )



    puntaje_lexico = (

        calcular_puntaje_lexico(

            pregunta,

            texto_completo,

        )

    )



    puntaje = (

        (

            puntaje_semantico

            * PESO_SEMANTICO

        )

        + (

            puntaje_lexico

            * PESO_LEXICO

        )

    )



    puntaje += calcular_ajuste_categoria(

        tema,

        metadata,

    )



    puntaje += calcular_ajuste_topic(

        pregunta,

        metadata,

    )



    puntaje += (

        calcular_ajuste_objeto_topic(

            objetos,

            metadata,

        )

    )



    identificadores_pregunta = (

        extraer_identificadores(

            pregunta

        )

    )



    if identificadores_pregunta:

        texto_candidato = (

            construir_texto_candidato(

                documento,

                metadata,

            )

        )



        if candidato_contiene_identificador(

            identificadores_pregunta,

            texto_candidato,

        ):

            puntaje += (

                BONIFICACION_IDENTIFICADOR

            )



    if (

        metadata.get(

            "content_role"

        )

        == "regla"

    ):

        puntaje -= (

            PENALIZACION_REGLA

        )



    return max(

        0.0,

        puntaje,

    )





def bonificacion_fuente_especifica(tema, metadata):
    """Prefiere el tema exacto sin convertir un resultado débil en válido."""
    if tema not in TEMAS_FUENTE_ESPECIFICA:
        return 0.0
    if metadata.get("content_role") == "regla":
        return 0.0
    if obtener_tema_metadata(metadata) != tema:
        return 0.0
    return BONIFICACION_FUENTE_ESPECIFICA


def filtrar_resultados_secundarios(

    encontrados,

):

    if not encontrados:

        return []



    mejor = encontrados[0]



    mejor_puntaje = mejor[

        "puntaje_hibrido"

    ]



    seleccionados = [

        mejor

    ]



    if mejor_puntaje <= 0:

        return seleccionados



    minimo_relativo = (

        mejor_puntaje

        * RELACION_MINIMA_RESULTADO_SECUNDARIO

    )



    for item in encontrados[1:]:

        puntaje = item[

            "puntaje_hibrido"

        ]



        if puntaje < minimo_relativo:

            continue



        seleccionados.append(

            item

        )



        if (

            len(seleccionados)

            >= MAX_RESULTADOS_FINALES

        ):

            break



    return seleccionados





@lru_cache(maxsize=1)

def crear_embedding_function():

    return (

        embedding_functions

        .SentenceTransformerEmbeddingFunction(

            model_name=MODELO_EMBEDDINGS

        )

    )





@lru_cache(maxsize=4)
def _obtener_coleccion_por_nombre(nombre):
    if not RUTA_CHROMA.exists():
        return None

    cliente = chromadb.PersistentClient(path=str(RUTA_CHROMA))
    nombres = [coleccion.name for coleccion in cliente.list_collections()]
    if nombre not in nombres:
        return None

    return cliente.get_collection(
        name=nombre,
        embedding_function=crear_embedding_function(),
    )


def obtener_coleccion():
    # La versión se consulta en cada petición, incluso en otros procesos.
    nombre = leer_coleccion_activa()
    return _obtener_coleccion_por_nombre(nombre)


def recargar_rag():
    _obtener_coleccion_por_nombre.cache_clear()


def disponible():

    return (

        obtener_coleccion()

        is not None

    )





def respuesta_vacia():

    return {

        "encontrado": False,

        "contenido": "",

        "fuentes": [],

        "resultados": [],

    }





def construir_respuesta(

    encontrados,

):

    if not encontrados:

        return respuesta_vacia()



    contenido = "\n\n".join(

        item["contenido"]

        for item in encontrados

    )



    fuentes = list(

        dict.fromkeys(

            item["metadata"].get(

                "source",

                "desconocido",

            )

            for item in encontrados

        )

    )



    return {

        "encontrado": True,

        "contenido": contenido,

        "fuentes": fuentes,

        "resultados": encontrados,

    }





def consultar_simple(

    pregunta,

    tema_forzado=None,

):

    coleccion = obtener_coleccion()



    if coleccion is None:

        return respuesta_vacia()



    cantidad_total = (

        coleccion.count()

    )



    cantidad = min(

        CANDIDATOS_INICIALES,

        cantidad_total,

    )



    if cantidad <= 0:

        return respuesta_vacia()



    if tema_forzado is None:

        tema = detectar_tema(

            pregunta

        )

    else:

        tema = tema_forzado



    consulta_busqueda = (

        expandir_consulta(

            pregunta,

            tema,

        )

    )



    resultados = coleccion.query(

        query_texts=[

            consulta_busqueda

        ],

        n_results=cantidad,

        include=[

            "documents",

            "metadatas",

            "distances",

        ],

    )



    documentos = resultados.get(

        "documents",

        [[]],

    )[0]



    metadatos = resultados.get(

        "metadatas",

        [[]],

    )[0]



    distancias = resultados.get(

        "distances",

        [[]],

    )[0]



    objetos = (

        obtener_objetos_especificos(

            pregunta,

            tema,

        )

    )



    identificadores_pregunta = (

        extraer_identificadores(

            pregunta

        )

    )



    candidatos = []



    for documento, metadata, distancia in zip(

        documentos,

        metadatos,

        distancias,

    ):

        texto_candidato = (

            construir_texto_candidato(

                documento,

                metadata,

            )

        )



        coincide_identificador = (

            candidato_contiene_identificador(

                identificadores_pregunta,

                texto_candidato,

            )

        )



        if (

            identificadores_pregunta

            and not coincide_identificador

        ):

            continue



        if (

            distancia

            > DISTANCIA_MAXIMA_SEGURIDAD

            and not identificadores_pregunta

        ):

            continue



        categoria = (

            obtener_categoria_metadata(

                metadata

            )

        )



        topic = (

            obtener_tema_metadata(

                metadata

            )

        )



        texto_objeto = (

            f"{categoria}\n"

            f"{topic}\n"

            f"{metadata.get('section', '')}\n"

            f"{documento}"

        )



        if (

            objetos

            and not objeto_presente(

                objetos,

                texto_objeto,

            )

        ):

            continue



        puntaje = (

            calcular_puntaje_hibrido(

                consulta_busqueda,

                documento,

                metadata,

                distancia,

                tema,

                objetos,

            )

        )



        candidatos.append(

            {

                "contenido": documento,

                "metadata": metadata,

                "distancia": distancia,

                "puntaje_hibrido": (
                    puntaje + bonificacion_fuente_especifica(
                        tema, metadata,
                    )
                ),
                # El umbral usa el puntaje original, sin bonificación.
                "puntaje_base": puntaje,

            }

        )



    if tema == "contacto":

        subtema_contacto = (

            detectar_subtema_contacto(

                pregunta

            )

        )



        if subtema_contacto is not None:

            candidatos_subtema = [

                item

                for item in candidatos

                if candidato_corresponde_subtema_contacto(

                    item["contenido"],

                    item["metadata"],

                    subtema_contacto,

                )

            ]



            if candidatos_subtema:

                candidatos = candidatos_subtema



    candidatos.sort(

        key=lambda item: (

            item["metadata"].get(

                "content_role",

                "",

            )

            != "regla",

            item[

                "puntaje_hibrido"

            ],

        ),

        reverse=True,

    )



    if tema is None:

        puntaje_minimo = (

            PUNTAJE_MINIMO_SIN_TEMA

        )

    else:

        puntaje_minimo = (

            PUNTAJE_MINIMO

        )



    encontrados = [

        item

        for item in candidatos

        if (

            item[

                "puntaje_base"

            ]

            >= puntaje_minimo

        )

    ]



    if not encontrados:

        return respuesta_vacia()



    encontrados = (

        filtrar_resultados_secundarios(

            encontrados

        )

    )



    encontrados = encontrados[

        :MAX_RESULTADOS_FINALES

    ]



    return construir_respuesta(

        encontrados

    )





def combinar_respuestas_multi(

    respuestas,

):

    resultados_por_respuesta = [

        respuesta.get(

            "resultados",

            [],

        )

        for respuesta in respuestas

        if respuesta.get(

            "encontrado",

            False,

        )

    ]



    if not resultados_por_respuesta:

        return respuesta_vacia()



    combinados = []

    claves = set()



    for posicion in range(

        MAX_RESULTADOS_FINALES

    ):

        for resultados in (

            resultados_por_respuesta

        ):

            if posicion >= len(

                resultados

            ):

                continue



            item = resultados[

                posicion

            ]



            fuente = (

                item[

                    "metadata"

                ].get(

                    "source",

                    "",

                )

            )



            clave = (

                fuente,

                item["contenido"],

            )



            if clave in claves:

                continue



            claves.add(

                clave

            )



            combinados.append(

                item

            )



            if (

                len(combinados)

                >= MAX_RESULTADOS_MULTI

            ):

                return construir_respuesta(

                    combinados

                )



    return construir_respuesta(

        combinados

    )





def consultar_rag(

    pregunta,

):

    if es_consulta_dinamica(

        pregunta

    ):

        return respuesta_vacia()



    temas = detectar_temas(

        pregunta

    )



    if es_multi_intencion(

        pregunta,

        temas,

    ):

        respuestas = []



        for tema in temas:

            respuesta = consultar_simple(

                pregunta,

                tema_forzado=tema,

            )



            respuestas.append(

                respuesta

            )



        return (

            combinar_respuestas_multi(

                respuestas

            )

        )



    tema = (

        temas[0]

        if temas

        else None

    )



    return consultar_simple(

        pregunta,

        tema_forzado=tema,

    )