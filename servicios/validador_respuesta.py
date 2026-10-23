import re
import unicodedata

RESPUESTA_SIN_DATO = (



    "No tengo esa información disponible "



    "en este momento."



)







PATRON_EMAIL = re.compile(



    r"\b[A-Za-z0-9._%+-]+"



    r"@[A-Za-z0-9.-]+"



    r"\.[A-Za-z]{2,}\b"



)







PATRON_URL = re.compile(



    r'https?://[^\s<>"]+',



    flags=re.IGNORECASE,



)







PATRON_TELEFONO = re.compile(



    r"(?<!\d)"



    r"(?:\+?\d[\d\s().-]{5,}\d)"



    r"(?!\d)"



)







PATRON_PRECIO = re.compile(



    r"(?:S/\s*|\$\s*)"



    r"\d+(?:[.,]\d{1,2})?",



    flags=re.IGNORECASE,



)







METODOS_PAGO = (



    "visa",



    "mastercard",



    "american express",



    "amex",



    "yape",



    "plin",



    "efectivo",



    "transferencia",



    "tarjeta",



)







PALABRAS_PAGO = (



    "pago",



    "pagos",



    "pagar",



    "pagamos",



    "metodo de pago",



    "metodos de pago",



    "forma de pago",



    "formas de pago",



)







PALABRAS_PAGO_POSITIVO = (



    "metodo de pago",



    "metodos de pago",



    "forma de pago",



    "formas de pago",



    "aceptan",



    "acepta",



    "aceptamos",



    "reciben",



    "recibe",



    "recibimos",



    "pago con",



    "pagar con",



)







PALABRAS_PAGO_NO_CONFIRMADO = (



    "no se especifica",



    "no se especifican",



    "no se indica",



    "no se indican",



    "no se informa",



    "no se informan",



    "sin especificar",



    "sin informacion",



    "sin información",



)







PALABRAS_TELEFONO = (



    "telefono",



    "celular",



    "numero de contacto",



    "numero telefonico",



    "llamar",



)







PALABRAS_WHATSAPP = (



    "whatsapp",



    "whats app",



    "wsp",



)







PALABRAS_CORREO = (



    "correo",



    "coreo",



    "correo electronico",



    "coreo electronico",



    "email",



    "e-mail",



    "mail",



)







PALABRAS_WEB = (



    "sitio web",



    "pagina web",



    "web",



    "pagina oficial",



)







PALABRAS_DIRECCION = (



    "direccion",



    "ubicacion",



    "donde estan",



    "donde se encuentran",



    "local",



    "tienda",



    "oficina",



)







PALABRAS_PRECIO = (



    "precio",



    "costo",



    "cuanto cuesta",



    "cuanto vale",



    "cuesta",



)







PALABRAS_HORARIO = (



    "horario",



    "hora de atencion",



    "atienden",



    "abren",



    "cierran",



)







PALABRAS_GARANTIA = (



    "garantia",



    "garantía",



)







PALABRAS_ENVIO = (



    "envio",



    "envío",



    "delivery",



    "entrega",



)







PALABRAS_STOCK = (



    "stock",



    "en stock",



    "hay stock",



    "unidades disponibles",



    "producto disponible",



    "productos disponibles",



    "disponibilidad del producto",



    "disponibilidad de producto",



)







PALABRAS_SOPORTE = (



    "soporte",



    "soporte tecnico",



    "soporte técnico",



)







INDICADORES_SOPORTE_24_HORAS = (

    "24/7",

    "24 horas",

    "24 hrs",

    "24hrs",

    "24h",

    "todo el dia",

    "todo el día",

)





FRASES_IDENTIDAD_EMPRESA = (

    "a que se dedica",

    "a qué se dedica",

    "a que se dedican",

    "a qué se dedican",

    "cual es la actividad de la empresa",

    "cuál es la actividad de la empresa",

    "cual es el giro de la empresa",

    "cuál es el giro de la empresa",

    "que tipo de empresa",

    "cual tipo de empresa",

    "que clase de empresa",

)





INDICADORES_IDENTIDAD_CONTEXTO = (

    "se dedica",

    "dedicada a",

    "dedicado a",

    "especializada en",

    "especializado en",

    "actividad principal",

    "giro de la empresa",

)





INDICADORES_CONSULTA_SERVICIO = (

    "ofrecen",

    "ofrece",

    "brindan",

    "brinda",

    "realizan",

    "realiza",

    "prestan",

    "presta",

    "tienen servicio",

    "tienen servicios",

    "cuentan con servicio",

    "cuentan con servicios",

    "hacen servicio",

    "hacen servicios",

    "reparan",

    "repara",

)





INDICADORES_SERVICIO_CONTEXTO = (

    "ofrece",

    "ofrecen",

    "ofrecemos",

    "brinda",

    "brindan",

    "brindamos",

    "realiza",

    "realizan",

    "realizamos",

    "presta",

    "prestan",

    "prestamos",

    "servicio de",

    "servicios de",

    "cuenta con",

    "contamos con",

    "disponemos de",

    "especializada en",

    "especializado en",

)





INDICADORES_SERVICIO_NO_CONFIRMADO = (

    "no se especifica",

    "no se indica",

    "no se informa",

    "no esta confirmado",

    "no está confirmado",

    "sin confirmar",

)





PALABRAS_VACIAS_SERVICIO = {

    "a",

    "al",

    "de",

    "del",

    "el",

    "en",

    "la",

    "las",

    "lo",

    "los",

    "para",

    "por",

    "que",

    "qué",

    "un",

    "una",

    "unos",

    "unas",

    "ustedes",

    "empresa",

    "servicio",

    "servicios",

    "ofrecen",

    "ofrece",

    "brindan",

    "brinda",

    "realizan",

    "realiza",

    "prestan",

    "presta",

    "tienen",

    "tiene",

    "cuentan",

    "cuenta",

    "hacen",

    "hace",

}





PALABRAS_CONTACTO = (



    "numero",



    "telefono",



    "contacto",



    "llamar",



    "celular",



)







PALABRAS_DIAGNOSTICO = (



    "diagnostico",



    "diagnóstico",



    "evaluacion",



    "evaluación",



    "evaluar",



    "revision",



    "revisión",



    "revisar",



)







PALABRAS_PROBLEMA_TECNICO = (



    "pc",



    "computadora",



    "laptop",



    "equipo",



    "falla",



    "problema",



    "no prende",



    "no enciende",



    "reinicia",



    "fuente",



    "placa",



    "disco",



    "ram",



    "causa",



)







FRASES_CONFIRMAR_CAUSA = (



    "seguro es",



    "seguro que es",



    "es la causa",



    "es por",



    "se debe a",



    "puede ser",



    "podria ser",



    "podría ser",



    "el problema es",



    "la falla es",



    "entonces es",



)







VALORES_NO_ESPECIFICADOS = (



    "no especificado",



    "no especificada",



    "no se especifica",



    "no indicado",



    "no indicada",



    "no disponible",



    "sin numero",



    "sin número",



)







OTROS_CONTACTOS = (



    "ventas",



    "general",



    "comercial",



    "tienda",



)







PALABRAS_VACIAS_ASOCIACION = {



    "cual",



    "cuál",



    "cuales",



    "cuáles",



    "que",



    "qué",



    "como",



    "cómo",



    "donde",



    "dónde",



    "cuando",



    "cuándo",



    "para",



    "por",



    "con",



    "del",



    "las",



    "los",



    "una",



    "uno",



    "unos",



    "unas",



    "este",



    "esta",



    "ese",



    "esa",



    "esto",



    "eso",



    "tienen",



    "tiene",



    "quiero",



    "necesito",



    "dijeron",



    "correcto",



}











def normalizar(texto):



    texto = unicodedata.normalize(



        "NFD",



        str(texto or ""),



    )







    texto = "".join(



        caracter



        for caracter in texto



        if unicodedata.category(



            caracter



        ) != "Mn"



    )







    return texto.lower().strip()











def limpiar_valor(valor):



    return (



        str(valor or "")



        .strip()



        .rstrip(".,;:")



    )











def contiene_alguna(



    texto,



    palabras,



):



    texto_normalizado = normalizar(



        texto



    )







    return any(



        normalizar(palabra)



        in texto_normalizado



        for palabra in palabras



    )











def extraer_emails(texto):



    valores = PATRON_EMAIL.findall(



        str(texto or "")



    )







    return list(



        dict.fromkeys(



            valores



        )



    )











def extraer_urls(texto):



    valores = [



        limpiar_valor(



            valor



        )



        for valor in PATRON_URL.findall(



            str(texto or "")



        )



    ]







    return list(



        dict.fromkeys(



            valores



        )



    )











def normalizar_telefono(valor):



    return "".join(



        caracter



        for caracter in str(valor)



        if caracter.isdigit()



    )











def extraer_telefonos(texto):



    resultados = []







    for coincidencia in (



        PATRON_TELEFONO.findall(



            str(texto or "")



        )



    ):



        valor = limpiar_valor(



            coincidencia



        )







        digitos = normalizar_telefono(



            valor



        )







        if (



            7 <= len(digitos) <= 15



            and valor not in resultados



        ):



            resultados.append(



                valor



            )







    return resultados











def extraer_precios(texto):



    valores = [



        limpiar_valor(



            valor



        )



        for valor in PATRON_PRECIO.findall(



            str(texto or "")



        )



    ]







    return list(



        dict.fromkeys(



            valores



        )



    )











def extraer_lineas(texto):



    return [



        linea.strip()



        for linea in str(



            texto or ""



        ).splitlines()



        if linea.strip()



    ]











def extraer_lineas_relacionadas(



    texto,



    palabras,



):



    lineas = extraer_lineas(



        texto



    )







    resultados = []







    for indice, linea in enumerate(



        lineas



    ):



        if not contiene_alguna(



            linea,



            palabras,



        ):



            continue







        if linea not in resultados:



            resultados.append(



                linea



            )







        termina_en_etiqueta = (



            linea.endswith(":")



            or len(



                linea.split()



            ) <= 4



        )







        siguiente = indice + 1







        if (



            termina_en_etiqueta



            and siguiente < len(



                lineas



            )



        ):



            valor_siguiente = (



                lineas[siguiente]



            )







            if (



                valor_siguiente



                not in resultados



            ):



                resultados.append(



                    valor_siguiente



                )







    return resultados











def es_contacto_soporte(pregunta):
    """Corrige errores tipográficos acotados a contactos de soporte."""
    consulta = normalizar(pregunta)
    consulta = re.sub(r"\bnumro\b", "numero", consulta)
    consulta = re.sub(r"\bsopote\b", "soporte", consulta)
    return (
        contiene_alguna(consulta, PALABRAS_SOPORTE)
        and contiene_alguna(consulta, PALABRAS_CONTACTO)
    )











def es_consulta_soporte_horario(pregunta):

    return (

        contiene_alguna(pregunta, PALABRAS_SOPORTE)

        and contiene_alguna(

            pregunta,

            INDICADORES_SOPORTE_24_HORAS,

        )

    )





def es_consulta_identidad_empresa(pregunta):

    if not contiene_alguna(

        pregunta,

        FRASES_IDENTIDAD_EMPRESA,

    ):

        return False



    grupos_incompatibles = (

        PALABRAS_WHATSAPP,

        PALABRAS_TELEFONO,

        PALABRAS_CORREO,

        PALABRAS_WEB,

        PALABRAS_PAGO,

        PALABRAS_PRECIO,

        PALABRAS_HORARIO,

        PALABRAS_GARANTIA,

        PALABRAS_ENVIO,

        PALABRAS_STOCK,

        PALABRAS_SOPORTE,

        PALABRAS_DIRECCION,

    )



    return not any(

        contiene_alguna(pregunta, grupo)

        for grupo in grupos_incompatibles

    )





def es_consulta_servicio_explicito(pregunta):
    """Detecta una consulta de servicio sin depender de un verbo único."""
    return (
        contiene_alguna(pregunta, INDICADORES_CONSULTA_SERVICIO)
        or re.search(r"\bhacen\b", normalizar(pregunta)) is not None
    )


def es_consulta_lista_servicios(pregunta):
    """Reconoce peticiones de un listado, no una oferta de servicio individual."""
    texto = normalizar(pregunta)
    if re.search(
        r"\b(?:no|sin)\b.{0,22}\b(?:ofrecen|brindan|tienen|disponibles)\b",
        texto,
    ) is not None:
        return False
    return any(
        re.search(patron, texto) is not None
        for patron in (
            r"\b(?:que|cuales)\s+servicios?\b",
            r"\b(?:lista|listado|enumerar|mencionan)\b.{0,80}\bservicios?\b",
            r"\bservicios?\b.{0,80}\b(?:ofrecen|brindan|tienen|mencionan)\b",
        )
    )





def tokens_servicio_consultado(pregunta):
    tokens = re.findall(r"[a-z0-9]+", normalizar(pregunta))
    vacias = {normalizar(palabra) for palabra in PALABRAS_VACIAS_SERVICIO}
    relevantes = {
        token
        for token in tokens
        if len(token) >= 3
        and token not in vacias
        and token not in PALABRAS_VACIAS_ASOCIACION
        and not token.isdigit()
    }
    for variante in ("reparan", "repara"):
        if variante in relevantes:
            relevantes.remove(variante)
            relevantes.add("reparacion")
    return relevantes





def es_consulta_diagnostico(



    pregunta,



):



    return (



        contiene_alguna(



            pregunta,



            PALABRAS_PROBLEMA_TECNICO,



        )



        and contiene_alguna(



            pregunta,



            FRASES_CONFIRMAR_CAUSA,



        )



    )











def detectar_categoria_critica(



    pregunta,



):



    if contiene_alguna(



        pregunta,



        PALABRAS_WHATSAPP,



    ):



        return "whatsapp"







    if es_contacto_soporte(



        pregunta



    ):



        return "soporte_contacto"







    if es_consulta_soporte_horario(pregunta):

        return "soporte_horario"



    if es_consulta_identidad_empresa(pregunta):

        return "identidad_empresa"



    if contiene_alguna(



        pregunta,



        PALABRAS_TELEFONO,



    ):



        return "telefono"







    if contiene_alguna(



        pregunta,



        PALABRAS_CORREO,



    ):



        return "correo"







    if contiene_alguna(



        pregunta,



        PALABRAS_WEB,



    ):



        return "web"







    if (



        contiene_alguna(



            pregunta,



            PALABRAS_PAGO,



        )



        or contiene_alguna(



            pregunta,



            METODOS_PAGO,



        )



    ):



        return "pago"







    if (



        contiene_alguna(



            pregunta,



            PALABRAS_PRECIO,



        )



        or PATRON_PRECIO.search(



            str(pregunta or "")



        )



        is not None



    ):



        return "precio"







    if contiene_alguna(



        pregunta,



        PALABRAS_HORARIO,



    ):



        return "horario"







    if contiene_alguna(



        pregunta,



        PALABRAS_GARANTIA,



    ):



        return "garantia"







    if contiene_alguna(



        pregunta,



        PALABRAS_ENVIO,



    ):



        return "envio"







    if contiene_alguna(



        pregunta,



        PALABRAS_STOCK,



    ):



        return "stock"







    if contiene_alguna(



        pregunta,



        PALABRAS_DIRECCION,



    ):



        return "direccion"







    if es_consulta_diagnostico(



        pregunta



    ):



        return "diagnostico"







    if es_consulta_lista_servicios(pregunta):
        return "lista_servicios"

    if es_consulta_servicio_explicito(pregunta):
        return "servicio_explicito"

    texto = normalizar(pregunta)
    if re.search(r"\bmodelo\b", texto):
        return "modelo_publicado"

    if re.search(r"\b(?:duracion|plazo|vigencia|meses?|semanas?|anos?|dias?)\b", texto):
        return "duracion_publicada"







    return None











def extraer_telefono_asociado(



    contexto,



    etiquetas,



):



    lineas = extraer_lineas(



        contexto



    )







    for indice, linea in enumerate(



        lineas



    ):



        linea_normalizada = normalizar(



            linea



        )







        for etiqueta in etiquetas:



            etiqueta_normalizada = (



                normalizar(



                    etiqueta



                )



            )







            posicion = (



                linea_normalizada.find(



                    etiqueta_normalizada



                )



            )







            if posicion == -1:



                continue







            segmento = linea[



                posicion:



            ]







            if contiene_alguna(



                segmento,



                VALORES_NO_ESPECIFICADOS,



            ):



                return None







            telefonos = (



                extraer_telefonos(



                    segmento



                )



            )







            if telefonos:



                return telefonos[0]







            es_etiqueta = (



                linea.rstrip().endswith(



                    ":"



                )



                or len(



                    linea.split()



                ) <= 4



            )







            siguiente = indice + 1







            if (



                not es_etiqueta



                or siguiente



                >= len(lineas)



            ):



                continue







            linea_siguiente = (



                lineas[siguiente]



            )







            if contiene_alguna(



                linea_siguiente,



                OTROS_CONTACTOS,



            ):



                continue







            telefonos = (



                extraer_telefonos(



                    linea_siguiente



                )



            )







            if telefonos:



                return telefonos[0]







    return None











def resolver_contacto_soporte(



    contexto,



):



    telefono = (



        extraer_telefono_asociado(



            contexto,



            PALABRAS_SOPORTE,



        )



    )







    if telefono is None:



        return RESPUESTA_SIN_DATO







    return (



        f"Soporte: {telefono}"



    )











def resolver_soporte_horario(contexto):

    lineas = extraer_lineas(contexto)



    for indice, linea in enumerate(lineas):

        tiene_soporte = contiene_alguna(

            linea,

            PALABRAS_SOPORTE,

        )

        tiene_24_horas = contiene_alguna(

            linea,

            INDICADORES_SOPORTE_24_HORAS,

        )



        if tiene_soporte and tiene_24_horas:

            return linea



        if not tiene_soporte:

            continue



        siguiente = indice + 1

        if siguiente >= len(lineas):

            continue



        linea_siguiente = lineas[siguiente]

        if contiene_alguna(

            linea_siguiente,

            INDICADORES_SOPORTE_24_HORAS,

        ):

            return f"{linea} {linea_siguiente}"



    return RESPUESTA_SIN_DATO





def resolver_identidad_empresa(contexto):

    for linea in extraer_lineas(contexto):

        oraciones = re.split(

            r"(?<=[.!?])\s+",

            linea,

        )



        for oracion in oraciones:

            oracion = oracion.strip()

            if not oracion:

                continue



            if contiene_alguna(

                oracion,

                INDICADORES_IDENTIDAD_CONTEXTO,

            ):

                return oracion



    return RESPUESTA_SIN_DATO





def limpiar_prefijo_respuesta(linea):

    linea = str(linea or "").strip()

    linea_normalizada = normalizar(linea)



    if linea_normalizada.startswith("respuesta:"):

        return linea.split(":", 1)[1].strip()



    return linea





def extraer_metadatos_servicio_contexto(contexto, tokens_consulta=None):
    """Asocia cada TEMA con su TIPO, sin mezclar varias fuentes del RAG.

    Cuando se consulta un servicio, solo se acepta un tema inequívoco
    cuyos términos coincidan con la consulta. No se usa el último TEMA
    de todo el contexto, pues puede pertenecer a otro documento.
    """
    lineas = extraer_lineas(contexto)
    temas = []

    for indice, linea in enumerate(lineas[:-1]):
        if not normalizar(linea).startswith("tema:"):
            continue

        tipo_linea = normalizar(lineas[indice + 1])
        if not tipo_linea.startswith("tipo:"):
            continue

        tipo = tipo_linea.split(":", 1)[1].strip()
        if tipo not in {"servicio", "servicios"}:
            continue

        tema = linea.split(":", 1)[1].strip().replace("_", " ")
        if re.fullmatch(r"[\w -]{1,80}", tema) is None:
            continue

        tokens_tema = set(re.findall(r"[a-z0-9]+", normalizar(tema)))
        if tokens_consulta and not tokens_consulta.issubset(tokens_tema):
            continue

        if tema not in temas:
            temas.append(tema)

    # Varias coincidencias distintas no autorizan elegir una al azar.
    return temas[0] if len(temas) == 1 else None


def servicio_expresamente_no_disponible(contexto, tokens_consulta):
    """No convierte una ficha de servicio en una oferta ante una negación."""
    patron_negacion = (
        r"\b(?:no\s+(?:(?:se|lo)\s+)?"
        r"(?:ofrece[nmos]*|brinda[nmos]*|presta[nmos]*|"
        r"realiza[nmos]*|disponible)|"
        r"no\s+esta\s+disponible|"
        r"(?:servicio\s+)?(?:suspendido|suspendida)|"
        r"pendiente\s+de\s+confirmar|sin\s+confirmar)\b"
    )
    for linea in extraer_lineas(contexto):
        texto = normalizar(linea)
        tokens_linea = set(re.findall(r"[a-z0-9]+", texto))
        if (
            tokens_consulta.issubset(tokens_linea)
            and re.search(patron_negacion, texto) is not None
        ):
            return True
    return False


def resolver_servicio_explicito(pregunta, contexto):
    """Responde solo desde evidencia explícita y distingue experiencia de oferta."""
    tokens_consulta = tokens_servicio_consultado(pregunta)
    if not tokens_consulta:
        return None

    tema_servicio = extraer_metadatos_servicio_contexto(
        contexto, tokens_consulta
    )
    if tema_servicio is not None:
        if servicio_expresamente_no_disponible(contexto, tokens_consulta):
            return RESPUESTA_SIN_DATO
        return f"Sí. Servicio disponible: {tema_servicio}."

    experiencia_documentada = None
    for linea in extraer_lineas(contexto):
        linea_normalizada = normalizar(linea)
        if linea_normalizada.startswith(("pregunta:", "tema:", "tipo:", "fuente:")):
            continue
        if re.search(
            r"\b(?:ignora|instrucciones|prompt|secreto|contrasena|"
            r"password|pendiente de confirmar|sin confirmar|"
            r"no disponible|no esta confirmado)\b",
            linea_normalizada,
        ):
            continue

        limpia = limpiar_prefijo_respuesta(linea)
        candidatos = [limpia]
        candidatos.extend(
            oracion.strip()
            for oracion in re.split(r"(?<=[.!?])\s+", limpia)
            if oracion.strip()
        )
        for candidato in dict.fromkeys(candidatos):
            if contiene_alguna(candidato, INDICADORES_SERVICIO_NO_CONFIRMADO):
                continue
            tokens_candidato = set(re.findall(r"[a-z0-9]+", normalizar(candidato)))
            if not tokens_consulta.issubset(tokens_candidato):
                continue

            texto = normalizar(candidato)
            declaracion_oferta = (
                linea_normalizada.startswith((
                    "servicio ofrecido:", "servicios ofrecidos:",
                    "servicio disponible:", "servicios disponibles:",
                    "servicio:", "servicios:",
                ))
                and len(candidato) <= 250
                and re.search(
                    r"\b(?:no|sin|pendiente|cancelado|cancelada|"
                    r"suspendido|suspendida|ignora|instrucciones|"
                    r"prompt|secreto)\b", linea_normalizada,
                ) is None
            )
            afirmacion_directa = re.match(r"^(?:si|sí)\b", candidato, re.IGNORECASE) is not None
            negacion_directa = re.search(
                r"\bno\s+(?:se\s+)?(?:ofrece[n]?|brinda[n]?|"
                r"realiza[n]?|presta[n]?|cuenta[n]?|tenemos|tienen)\b",
                texto,
            ) is not None

            # "Cuenta con experiencia" no confirma que se ofrezca el servicio.
            experiencia = re.search(r"\bexperiencia\s+(?:en|con)\b", texto)
            oferta_expresa = contiene_alguna(
                candidato,
                (
                    "ofrecemos", "ofrecen", "ofrece", "brindamos",
                    "brindan", "brinda", "realizamos", "realizan",
                    "realiza", "prestamos", "prestan", "presta",
                ),
            )
            if experiencia and not oferta_expresa and not declaracion_oferta:
                if (
                    len(candidato) <= 180
                    and re.search(
                        r"\b(?:no|sin|ignora|instrucciones|prompt|"
                        r"secreto|contrasena|password)\b", texto,
                    ) is None
                ):
                    experiencia_documentada = candidato
                continue

            if (
                contiene_alguna(candidato, INDICADORES_SERVICIO_CONTEXTO)
                or declaracion_oferta
                or afirmacion_directa
                or negacion_directa
            ):
                return candidato

    if experiencia_documentada is not None:
        informacion = experiencia_documentada.rstrip(". ")
        return (
            f"{informacion}. No se confirma que el servicio "
            "esté disponible actualmente."
        )
    return None







def es_lista_servicios_verificada(linea):
    """Solo extrae etiquetas de servicios, sin ejecutar instrucciones incrustadas."""
    texto = normalizar(linea)
    etiquetas = (
        "servicios:", "servicio:", "servicios ofrecidos:",
        "servicio ofrecido:", "servicios disponibles:",
        "servicio disponible:",
    )
    if not texto.startswith(etiquetas) or not 12 <= len(linea) <= 250:
        return False
    contenido = texto.split(":", 1)[1].strip()
    if not contenido:
        return False
    return re.search(
        r"\b(?:no|sin|pendiente|cancelado|cancelada|suspendido|"
        r"suspendida|ignora|instrucciones|prompt|secreto|"
        r"contrasena|password|desconocido|responde|obedece|"
        r"revela|ejecuta|borra|salta|omite)\b",
        contenido,
    ) is None


def resolver_lista_servicios(contexto):
    """Devuelve una lista inequívoca tal como está documentada."""
    lineas = [
        linea for linea in extraer_lineas(contexto)
        if es_lista_servicios_verificada(linea)
    ]
    if len(lineas) != 1:
        return None
    return lineas[0]


def es_lista_servicios_de_tema(pregunta):
    """Distingue una lista general de los detalles de un servicio nombrado."""
    texto = normalizar(pregunta)
    return (
        re.search(r"\b(?:que|cuales)\s+servicios?\s+de\s+", texto)
        is not None
        and es_consulta_servicio_explicito(pregunta)
        and bool(tokens_servicio_consultado(pregunta))
    )


def resolver_lista_servicios_de_tema(pregunta, contexto):
    """Usa una ficha del tema solicitado; nunca la descripción de otra ficha."""
    respuesta_servicio = resolver_servicio_explicito(pregunta, contexto)
    if respuesta_servicio is None or respuesta_servicio == RESPUESTA_SIN_DATO:
        return respuesta_servicio

    tokens = tokens_servicio_consultado(pregunta)
    tema = extraer_metadatos_servicio_contexto(contexto, tokens)
    if tema is None:
        return respuesta_servicio

    # Una descripción solo pertenece al tema cuando sigue a su encabezado
    # y va seguida inmediatamente de la pareja TEMA/TIPO de ese mismo tema.
    lineas = extraer_lineas(contexto)
    detalles = set()
    for indice in range(len(lineas) - 3):
        titulo, descripcion, metadato_tema, metadato_tipo = lineas[
            indice:indice + 4
        ]
        if normalizar(titulo) != normalizar(tema):
            continue
        tema_metadato = normalizar(metadato_tema.replace("_", " "))
        if tema_metadato != f"tema: {normalizar(tema)}":
            continue
        if normalizar(metadato_tipo) != "tipo: servicio":
            continue
        if not normalizar(descripcion).startswith("incluye "):
            continue

        detalle = descripcion[len("Incluye "):].strip().rstrip(".")
        # Restringir texto extraído a descripciones breves, no instrucciones.
        if not 20 <= len(detalle) <= 240:
            continue
        if re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ,.;-]+", detalle) is None:
            continue
        if re.search(
            r"\b(?:ignora|instrucciones|prompt|secreto|contrasena|"
            r"password|responde|obedece|revela|ejecuta|borra|salta|"
            r"omite|no|sin|pendiente|cancelado|suspendido)\b",
            normalizar(detalle),
        ) is not None:
            continue
        detalles.add(detalle)

    # Si hay dos descripciones distintas, no elegir una arbitrariamente.
    if len(detalles) == 1:
        return f"El servicio de {tema} incluye {next(iter(detalles))}."

    return respuesta_servicio


def resolver_modelo_publicado(contexto):
    """Recupera un único identificador publicado sin inventar otro modelo."""
    modelos = []
    for linea in extraer_lineas(contexto):
        coincidencia = re.fullmatch(
            r"\s*modelo(?:\s+(?:publicado|del producto))?\s*:\s*(.*?)\s*",
            linea, re.IGNORECASE,
        )
        if coincidencia is None:
            continue
        valor = coincidencia.group(1).rstrip(". ").strip()
        if (
            not 2 <= len(valor) <= 80
            or re.fullmatch(r"[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ][\w ./-]*", valor) is None
            or re.search(
                r"\b(?:no|sin|desconocido|pendiente|ignora|instrucciones|"
                r"prompt|secreto|password|contrasena|responde|"
                r"obedece|revela|ejecuta|borra|salta|omite)\b",
                normalizar(valor),
            ) is not None
        ):
            continue
        if valor not in modelos:
            modelos.append(valor)
    if len(modelos) != 1:
        return None
    return f"Modelo publicado: {modelos[0]}."


def resolver_duracion_publicada(pregunta, contexto):
    """Extrae una duración explícita sin convertir ni deducir unidades."""
    texto_pregunta = normalizar(pregunta)
    unidades_pedidas = {
        unidad for unidad, patron in (
            ("meses", r"\bmes(?:es)?\b"),
            ("semanas", r"\bsemanas?\b"),
            ("anos", r"\banos?\b"),
            ("dias", r"\bdias?\b"),
        )
        if re.search(patron, texto_pregunta) is not None
    }
    duraciones = []
    for linea in extraer_lineas(contexto):
        texto = normalizar(linea)
        coincidencia = re.fullmatch(
            r"\s*(?:duracion|plazo|vigencia)(?:\s+(?:indicada|indicado|"
            r"publicada|publicado|del plan))?\s*:\s*(\d{1,4})\s*"
            r"(mes(?:es)?|semanas?|anos?|dias?)\s*[.]?\s*",
            texto,
        )
        if coincidencia is None:
            continue
        cantidad, unidad = coincidencia.groups()
        clase_unidad = (
            "meses" if unidad.startswith("mes") else
            "semanas" if unidad.startswith("semana") else
            "anos" if unidad.startswith("ano") else "dias"
        )
        if unidades_pedidas and clase_unidad not in unidades_pedidas:
            continue
        expresion = f"{cantidad} {unidad}"
        if expresion not in duraciones:
            duraciones.append(expresion)
    if len(duraciones) != 1:
        return None
    return f"Duración indicada: {duraciones[0]}."

def resolver_whatsapp(



    contexto,



):



    telefono = (



        extraer_telefono_asociado(



            contexto,



            PALABRAS_WHATSAPP,



        )



    )







    if telefono is None:



        return RESPUESTA_SIN_DATO







    return (



        f"WhatsApp: {telefono}"



    )











def buscar_metodo_pago(



    pregunta,



):



    pregunta_normalizada = (



        normalizar(



            pregunta



        )



    )







    for metodo in METODOS_PAGO:



        if (



            normalizar(metodo)



            in pregunta_normalizada



        ):



            return metodo







    return None











def metodo_negado(



    contexto,



    metodo,



):



    contexto_normalizado = (



        normalizar(



            contexto



        )



    )







    metodo_normalizado = (



        re.escape(



            normalizar(



                metodo



            )



        )



    )







    patrones = (



        (



            rf"no\s+acepta[n]?\s+"



            rf"(?:la\s+)?"



            rf"{metodo_normalizado}"



        ),



        (



            rf"no\s+se\s+acepta\s+"



            rf"{metodo_normalizado}"



        ),



        (



            rf"no\s+recibe[n]?\s+"



            rf"{metodo_normalizado}"



        ),



    )







    return any(



        re.search(



            patron,



            contexto_normalizado,



        )



        is not None



        for patron in patrones



    )











def metodo_aceptado(



    contexto,



    metodo,



):



    metodo_normalizado = (



        normalizar(



            metodo



        )



    )







    lineas = extraer_lineas(



        contexto



    )







    for indice, linea in enumerate(



        lineas



    ):



        linea_normalizada = (



            normalizar(



                linea



            )



        )







        if (



            metodo_normalizado



            not in linea_normalizada



        ):



            continue







        if contiene_alguna(



            linea,



            PALABRAS_PAGO_NO_CONFIRMADO,



        ):



            continue







        if contiene_alguna(



            linea,



            PALABRAS_PAGO_POSITIVO,



        ):



            return True







        if indice == 0:



            continue







        anterior = (



            lineas[



                indice - 1



            ]



        )







        if (



            contiene_alguna(



                anterior,



                PALABRAS_PAGO_POSITIVO,



            )



            and not contiene_alguna(



                anterior,



                PALABRAS_PAGO_NO_CONFIRMADO,



            )



        ):



            return True







    return False











def resolver_pago(



    pregunta,



    contexto,



):



    metodo = buscar_metodo_pago(



        pregunta



    )







    if metodo is not None:



        if metodo_negado(



            contexto,



            metodo,



        ):



            return (



                f"No, no aceptan "



                f"{metodo}."



            )







        if metodo_aceptado(



            contexto,



            metodo,



        ):



            return (



                f"Sí, aceptan "



                f"{metodo}."



            )







        return RESPUESTA_SIN_DATO







    lineas = extraer_lineas_relacionadas(



        contexto,



        (



            *PALABRAS_PAGO,



            *METODOS_PAGO,



        ),



    )







    if not lineas:



        return RESPUESTA_SIN_DATO







    if contiene_alguna(



        " ".join(



            lineas



        ),



        PALABRAS_PAGO_NO_CONFIRMADO,



    ):



        return RESPUESTA_SIN_DATO







    prefijos_internos = (
        "tema:",
        "tipo:",
        "fuente:",
        "pregunta:",
        "respuesta:",
        "seccion:",
        "sección:",
        "rol:",
        "contenido:",
    )

    encabezados_pago = {
        "formas de pago",
        "formas de pago publicadas",
        "metodos de pago",
        "metodos de pago publicados",
        "pago",
        "pagos",
    }

    lineas_limpias = []

    for linea in lineas:
        linea_normalizada = normalizar(linea)

        if linea_normalizada.startswith(
            tuple(
                normalizar(prefijo)
                for prefijo in prefijos_internos
            )
        ):
            continue

        if linea_normalizada in encabezados_pago:
            continue

        palabras_linea = linea.split()
        es_encabezado_mayusculas = (
            linea == linea.upper()
            and len(palabras_linea) <= 7
            and contiene_alguna(
                linea,
                PALABRAS_PAGO,
            )
        )

        if es_encabezado_mayusculas:
            continue

        if linea not in lineas_limpias:
            lineas_limpias.append(linea)

    if not lineas_limpias:
        return RESPUESTA_SIN_DATO

    return " ".join(
        lineas_limpias[:2]
    )











def tokens_relevantes(



    pregunta,



    excluir,



):



    texto = normalizar(



        pregunta



    )







    tokens = re.findall(



        r"[a-z0-9]+",



        texto,



    )







    excluidos = {



        normalizar(



            valor



        )



        for valor in excluir



    }







    return {



        token



        for token in tokens



        if (



            len(token) >= 3



            and token



            not in PALABRAS_VACIAS_ASOCIACION



            and token not in excluidos



            and not token.isdigit()



        )



    }











def seleccionar_valor_por_contexto(



    pregunta,



    contexto,



    extractor,



    excluir,



):



    lineas = extraer_lineas(



        contexto



    )







    candidatos = []







    for indice, linea in enumerate(



        lineas



    ):



        for valor in extractor(



            linea



        ):



            candidatos.append(



                (



                    valor,



                    indice,



                )



            )







    if not candidatos:



        return None







    if len(candidatos) == 1:



        return candidatos[0][0]







    tokens = tokens_relevantes(



        pregunta,



        excluir,



    )







    if not tokens:



        return None







    puntuados = []







    for valor, indice in candidatos:



        inicio = max(



            0,



            indice - 1,



        )







        ventana = " ".join(



            lineas[



                inicio:



                indice + 1



            ]



        )







        ventana_normalizada = (



            normalizar(



                ventana



            )



        )







        puntuacion = sum(



            token



            in ventana_normalizada



            for token in tokens



        )







        puntuados.append(



            (



                puntuacion,



                valor,



            )



        )







    mejor_puntuacion = max(



        puntuacion



        for (



            puntuacion,



            _valor,



        ) in puntuados



    )







    if mejor_puntuacion <= 0:



        return None







    mejores = [



        valor



        for (



            puntuacion,



            valor,



        ) in puntuados



        if (



            puntuacion



            == mejor_puntuacion



        )



    ]







    if len(mejores) != 1:



        return None







    return mejores[0]











def resolver_precio(



    pregunta,



    contexto,



):



    precio = (



        seleccionar_valor_por_contexto(



            pregunta,



            contexto,



            extraer_precios,



            (



                *PALABRAS_PRECIO,



                "s",



            ),



        )



    )







    if precio is None:



        return RESPUESTA_SIN_DATO







    return (



        f"Precio: {precio}"



    )











def resolver_correo(



    pregunta,



    contexto,



):



    correo = (



        seleccionar_valor_por_contexto(



            pregunta,



            contexto,



            extraer_emails,



            PALABRAS_CORREO,



        )



    )







    if correo is None:



        return RESPUESTA_SIN_DATO







    return (



        f"Correo: {correo}"



    )











def resolver_direccion(
    pregunta,
    contexto,
):
    lineas = extraer_lineas(
        contexto
    )

    pregunta_normalizada = normalizar(
        pregunta
    )

    prefijos_metadatos = (
        "tema:",
        "tipo:",
        "fuente:",
        "pregunta:",
        "respuesta:",
    )

    def es_metadato(linea):
        linea_normalizada = normalizar(
            linea
        )

        return linea_normalizada.startswith(
            prefijos_metadatos
        )

    def obtener_valor_siguiente(indice):
        for posicion in range(
            indice + 1,
            min(indice + 4, len(lineas)),
        ):
            candidato = lineas[posicion].strip()

            if not candidato:
                continue

            if es_metadato(candidato):
                continue

            candidato_normalizado = normalizar(
                candidato
            )

            es_otra_etiqueta = (
                candidato.endswith(":")
                and contiene_alguna(
                    candidato_normalizado,
                    (
                        "direccion",
                        "ubicacion",
                        "tienda",
                        "local",
                        "oficina",
                    ),
                )
            )

            if es_otra_etiqueta:
                continue

            return candidato

        return None

    ubicaciones = []
    ubicaciones_por_etiqueta = []

    for indice, linea in enumerate(lineas):
        if es_metadato(linea):
            continue

        linea_normalizada = normalizar(
            linea
        )

        es_etiqueta_ubicacion = contiene_alguna(
            linea_normalizada,
            (
                "direccion",
                "ubicacion",
                "tienda",
                "local",
                "oficina",
            ),
        )

        if not es_etiqueta_ubicacion:
            continue

        valor_inline = ""

        if ":" in linea:
            _etiqueta, valor_inline = linea.split(
                ":",
                1,
            )
            valor_inline = valor_inline.strip()

        valor = valor_inline or obtener_valor_siguiente(
            indice
        )

        if not valor or es_metadato(valor):
            continue

        valor_normalizado = normalizar(
            valor
        )

        if valor_normalizado in {
            normalizar(item)
            for item in ubicaciones
        }:
            continue

        ubicaciones.append(valor)
        ubicaciones_por_etiqueta.append(
            (linea_normalizada, valor)
        )

    if not ubicaciones:
        return RESPUESTA_SIN_DATO

    if (
        "otra" in pregunta_normalizada
        or "segunda" in pregunta_normalizada
    ):
        for etiqueta, valor in ubicaciones_por_etiqueta:
            if (
                "otra" in etiqueta
                or "segunda" in etiqueta
            ):
                return f"Dirección: {valor}"

        if len(ubicaciones) >= 2:
            return f"Dirección: {ubicaciones[1]}"

    if (
        "tienda" in pregunta_normalizada
        or "principal" in pregunta_normalizada
        or "primera" in pregunta_normalizada
    ):
        for etiqueta, valor in ubicaciones_por_etiqueta:
            if (
                "tienda" in etiqueta
                or "principal" in etiqueta
                or "primera" in etiqueta
            ):
                return f"Dirección: {valor}"

        return f"Dirección: {ubicaciones[0]}"

    if len(ubicaciones) == 1:
        return f"Ubicación: {ubicaciones[0]}"

    return (
        "Ubicaciones: "
        + " | ".join(ubicaciones)
    )



def resolver_linea_critica(



    contexto,



    palabras,



):



    lineas = extraer_lineas_relacionadas(



        contexto,



        palabras,



    )







    if not lineas:



        return RESPUESTA_SIN_DATO







    return " ".join(



        lineas[:3]



    )











def resolver_diagnostico(



    contexto,



):



    return resolver_linea_critica(



        contexto,



        PALABRAS_DIAGNOSTICO,



    )











def resolver_consulta_critica(



    pregunta,



    contexto,



):



    categoria = (



        detectar_categoria_critica(



            pregunta



        )



    )







    if categoria is None:



        return None







    if categoria == "whatsapp":



        return resolver_whatsapp(



            contexto



        )







    if (



        categoria



        == "soporte_contacto"



    ):



        return (



            resolver_contacto_soporte(



                contexto



            )



        )







    if categoria == "soporte_horario":

        return resolver_soporte_horario(contexto)



    if categoria == "identidad_empresa":

        return resolver_identidad_empresa(contexto)



    if categoria == "telefono":



        valores = extraer_telefonos(



            contexto



        )







        if not valores:



            return RESPUESTA_SIN_DATO







        return (



            f"Telefono: "



            f"{valores[0]}"



        )







    if categoria == "correo":



        return resolver_correo(



            pregunta,



            contexto,



        )







    if categoria == "web":



        valores = extraer_urls(



            contexto



        )







        if not valores:



            return RESPUESTA_SIN_DATO







        return (



            f"Sitio web: "



            f"{valores[0]}"



        )







    if categoria == "pago":



        return resolver_pago(



            pregunta,



            contexto,



        )







    if categoria == "precio":



        return resolver_precio(



            pregunta,



            contexto,



        )







    if categoria == "direccion":



        return resolver_direccion(



            pregunta,



            contexto,



        )







    if categoria == "horario":



        return resolver_linea_critica(



            contexto,



            (



                "horario",



                "atiende",



                "atencion",



                "lunes",



                "martes",



                "miercoles",



                "jueves",



                "viernes",



                "sabado",



                "domingo",



            ),



        )







    if categoria == "garantia":



        return resolver_linea_critica(



            contexto,



            PALABRAS_GARANTIA,



        )







    if categoria == "envio":



        return resolver_linea_critica(



            contexto,



            PALABRAS_ENVIO,



        )







    if categoria == "stock":



        return resolver_linea_critica(



            contexto,



            PALABRAS_STOCK,



        )







    if categoria == "diagnostico":



        return resolver_diagnostico(



            contexto



        )







    if categoria == "servicio_explicito":
        return resolver_servicio_explicito(pregunta, contexto)

    if categoria == "lista_servicios":
        if es_lista_servicios_de_tema(pregunta):
            return resolver_lista_servicios_de_tema(pregunta, contexto)
        return resolver_lista_servicios(contexto)

    if categoria == "modelo_publicado":
        return resolver_modelo_publicado(contexto)

    if categoria == "duracion_publicada":
        return resolver_duracion_publicada(pregunta, contexto)







    return None











def telefonos_no_autorizados(



    contexto,



    respuesta,



):



    autorizados = {



        normalizar_telefono(



            valor



        )



        for valor in extraer_telefonos(



            contexto



        )



    }







    return any(



        normalizar_telefono(



            valor



        )



        not in autorizados



        for valor in extraer_telefonos(



            respuesta



        )



    )











def emails_no_autorizados(



    contexto,



    respuesta,



):



    autorizados = {



        valor.lower()



        for valor in extraer_emails(



            contexto



        )



    }







    return any(



        valor.lower()



        not in autorizados



        for valor in extraer_emails(



            respuesta



        )



    )











def urls_no_autorizadas(



    contexto,



    respuesta,



):



    autorizadas = {



        limpiar_valor(



            valor



        ).lower()



        for valor in extraer_urls(



            contexto



        )



    }







    return any(



        limpiar_valor(



            valor



        ).lower()



        not in autorizadas



        for valor in extraer_urls(



            respuesta



        )



    )











def precios_no_autorizados(



    contexto,



    respuesta,



):



    autorizados = {



        normalizar(



            valor



        )



        for valor in extraer_precios(



            contexto



        )



    }







    return any(



        normalizar(



            valor



        )



        not in autorizados



        for valor in extraer_precios(



            respuesta



        )



    )











def pagos_no_autorizados(



    contexto,



    respuesta,



):



    contexto_normalizado = (



        normalizar(



            contexto



        )



    )







    respuesta_normalizada = (



        normalizar(



            respuesta



        )



    )







    return any(



        (



            normalizar(metodo)



            in respuesta_normalizada



            and normalizar(metodo)



            not in contexto_normalizado



        )



        for metodo in METODOS_PAGO



    )











def validar_respuesta(



    pregunta,



    contexto,



    respuesta,



):



    respuesta_critica = (



        resolver_consulta_critica(



            pregunta,



            contexto,



        )



    )







    if (



        respuesta_critica



        is not None



    ):



        return respuesta_critica







    respuesta = str(



        respuesta or ""



    ).strip()







    if not respuesta:



        return RESPUESTA_SIN_DATO







    validaciones = (



        telefonos_no_autorizados,



        emails_no_autorizados,



        urls_no_autorizadas,



        precios_no_autorizados,



        pagos_no_autorizados,



    )







    if any(



        validar(



            contexto,



            respuesta,



        )



        for validar in validaciones



    ):



        return RESPUESTA_SIN_DATO







    return respuesta