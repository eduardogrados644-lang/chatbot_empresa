
"""Pruebas de seguridad aisladas del panel web de empleados J&P.

Se copia el panel y sus dependencias a una carpeta temporal.
Se inicia un servidor local en un puerto independiente.

No conecta a Meta, no carga la IA y no modifica
los archivos empresariales del proyecto.
"""

import http.cookiejar
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent

ARCHIVOS_NECESARIOS = (
    "panel_empleados_demo.py",
    "derivacion.py",
    "gestion_empleados.py",
    "sesiones_empleados.py",
    "normalizador.py",
)


# ==========================================
# CLIENTE HTTP PARA LAS PRUEBAS
# ==========================================

class ClienteHTTP:

    def __init__(self, url):
        self.url = url
        self.cookies = http.cookiejar.CookieJar()

        self.navegador = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(
                self.cookies
            )
        )

        self.csrf = ""

    def solicitud(
        self,
        ruta,
        metodo="GET",
        datos=None,
        csrf=None,
        cabeceras=None,
        contenido_crudo=None,
    ):
        headers = {
            "Accept": "application/json"
        }

        if cabeceras:
            headers.update(cabeceras)

        cuerpo = None

        if metodo == "POST":

            headers.setdefault(
                "Content-Type",
                "application/json",
            )

            headers["X-CSRF-Token"] = (
                self.csrf
                if csrf is None
                else csrf
            )

            if contenido_crudo is None:

                cuerpo = json.dumps(
                    datos if datos is not None else {}
                ).encode("utf-8")

            else:
                cuerpo = contenido_crudo

        solicitud = urllib.request.Request(
            self.url + ruta,
            data=cuerpo,
            headers=headers,
            method=metodo,
        )

        try:
            respuesta = self.navegador.open(
                solicitud,
                timeout=8,
            )

        except urllib.error.HTTPError as error:
            respuesta = error

        with respuesta:

            texto = respuesta.read().decode(
                "utf-8",
                errors="replace",
            )

            try:
                respuesta_json = json.loads(texto)

            except ValueError:
                respuesta_json = {
                    "texto": texto
                }

            return (
                respuesta.status,
                respuesta_json,
                respuesta.headers,
            )

    def entrar(self, usuario, clave):

        estado, datos, cabeceras = self.solicitud(
            "/api/login",
            "POST",
            {
                "usuario": usuario,
                "clave": clave,
            },
        )

        if estado == 200:
            self.csrf = datos.get("csrf", "")

        return estado, datos, cabeceras


# ==========================================
# PREPARAR SERVIDOR AISLADO
# ==========================================

def reservar_puerto():

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    ) as servidor:

        servidor.bind(
            ("127.0.0.1", 0)
        )

        return servidor.getsockname()[1]


def iniciar_servidor_temporal(
    temporal,
    puerto,
):
    origen = (
        Path(temporal)
        / "codigo_ficticio"
    )

    origen.mkdir()

    for nombre in ARCHIVOS_NECESARIOS:

        archivo = PROYECTO / nombre

        if not archivo.is_file():
            raise FileNotFoundError(
                f"Falta {archivo}"
            )

        shutil.copy2(
            archivo,
            origen / nombre,
        )

    instruccion = (
        "import importlib.util,sys; "
        "from pathlib import Path; "
        "p=Path(sys.argv[1]).resolve(); "
        "s=importlib.util.spec_from_file_location("
        "'panel_seguridad_aislado',p); "
        "m=importlib.util.module_from_spec(s); "
        "s.loader.exec_module(m); "
        "m.PUERTO=int(sys.argv[2]); "
        "m.principal()"
    )

    ruta_log = (
        Path(temporal)
        / "inicio_local.log"
    )

    entorno = os.environ.copy()

    entorno.pop(
        "PYTHONPATH",
        None,
    )

    entorno.pop(
        "PYTHONHOME",
        None,
    )

    entorno["PYTHONDONTWRITEBYTECODE"] = "1"

    # El archivo log puede contener las claves
    # temporales de las cuentas ficticias.
    # No imprimirlas en los resultados.

    archivo_log = ruta_log.open(
        "w",
        encoding="utf-8",
    )

    try:

        proceso = subprocess.Popen(
            [
                sys.executable,
                "-u",
                "-c",
                instruccion,
                str(
                    origen
                    / "panel_empleados_demo.py"
                ),
                str(puerto),
            ],
            cwd=str(origen),
            env=entorno,
            stdout=archivo_log,
            stderr=subprocess.STDOUT,
        )

    finally:
        archivo_log.close()

    return proceso, ruta_log


def esperar_inicio(
    proceso,
    ruta_log,
    puerto,
):
    cuentas = {}

    hasta = time.monotonic() + 25

    while time.monotonic() < hasta:

        texto = ruta_log.read_text(
            encoding="utf-8",
            errors="replace",
        )

        coincidencias = re.findall(
            r"Cuenta:\s*(empleado_[12])\s*"
            r"\([^\n]*?\)\s*\|\s*"
            r"Clave temporal:\s*(\S+)",
            texto,
        )

        for usuario, clave in coincidencias:
            cuentas[usuario] = clave

        if len(cuentas) == 2:

            try:

                with socket.create_connection(
                    ("127.0.0.1", puerto),
                    timeout=0.5,
                ):
                    return cuentas

            except OSError:
                pass

        if proceso.poll() is not None:

            mensaje = re.sub(
                r"(Clave temporal:\s*)\S+",
                r"\1[OCULTA]",
                texto,
            )

            raise RuntimeError(
                "El panel no inicio: "
                + mensaje[-1400:]
            )

        time.sleep(0.15)

    raise TimeoutError(
        "El panel temporal no inicio a tiempo."
    )


# ==========================================
# REGISTRO DE RESULTADOS
# ==========================================

class Evaluacion:

    def __init__(self):
        self.aprobadas = 0
        self.fallidas = 0
        self.advertencias = 0

    def comprobar(
        self,
        condicion,
        nombre,
    ):
        if condicion:
            self.aprobadas += 1
            print("OK:", nombre)

        else:
            self.fallidas += 1
            print("FALLO:", nombre)

    def pendiente(self, nombre):
        self.advertencias += 1
        print("PENDIENTE:", nombre)


# ==========================================
# PRUEBAS DE SEGURIDAD
# ==========================================

def probar(
    puerto,
    claves,
    codigo_panel,
):
    pruebas = Evaluacion()

    url = f"http://127.0.0.1:{puerto}"

    anonimo = ClienteHTTP(url)
    uno = ClienteHTTP(url)
    dos = ClienteHTTP(url)

    # ==========================================
    # 1. ACCESO Y CREDENCIALES
    # ==========================================

    pruebas.comprobar(
        anonimo.solicitud(
            "/api/estado"
        )[0] == 401,
        "Sin sesion no se puede listar casos",
    )

    pruebas.comprobar(
        anonimo.solicitud(
            "/api/caso?id=2"
        )[0] == 401,
        "Sin sesion no se puede consultar un historial",
    )

    pruebas.comprobar(
        anonimo.solicitud(
            "/api/demo/nuevo",
            "POST",
            {},
        )[0] == 401,
        "Sin sesion no se puede crear un caso",
    )

    incorrecta = anonimo.entrar(
        "empleado_1",
        "clave_incorrecta",
    )[0]

    inexistente = anonimo.entrar(
        "usuario_inexistente",
        "clave_incorrecta",
    )[0]

    pruebas.comprobar(
        incorrecta == 401
        and inexistente == 401,
        "Credenciales invalidas y usuarios "
        "no existentes son rechazados",
    )

    ingreso_uno = uno.entrar(
        "empleado_1",
        claves["empleado_1"],
    )[0]

    ingreso_dos = dos.entrar(
        "empleado_2",
        claves["empleado_2"],
    )[0]

    pruebas.comprobar(
        ingreso_uno == 200
        and ingreso_dos == 200,
        "Dos empleados ficticios inician "
        "sesion de forma independiente",
    )

    pruebas.comprobar(
        bool(uno.csrf)
        and bool(dos.csrf)
        and uno.csrf != dos.csrf,
        "Cada sesion tiene su propio token CSRF",
    )

    cabeceras = uno.solicitud(
        "/api/estado"
    )[2]

    pruebas.comprobar(
        cabeceras.get(
            "X-Frame-Options",
            "",
        ).upper() == "DENY"
        and cabeceras.get(
            "X-Content-Type-Options",
            "",
        ).lower() == "nosniff"
        and "no-store" in cabeceras.get(
            "Cache-Control",
            "",
        ),
        "Respuestas API con cabeceras "
        "basicas de proteccion",
    )

    # ==========================================
    # 2. PROTECCION DE CASOS AJENOS
    # ==========================================

    lectura_uno = uno.solicitud(
        "/api/caso?id=2"
    )[0]

    lectura_dos = dos.solicitud(
        "/api/caso?id=3"
    )[0]

    pruebas.comprobar(
        lectura_uno == 200
        and lectura_dos == 200,
        "Cada empleado puede leer "
        "su caso asignado",
    )

    ajeno_uno = uno.solicitud(
        "/api/caso?id=3"
    )[0]

    ajeno_dos = dos.solicitud(
        "/api/caso?id=2"
    )[0]

    pruebas.comprobar(
        ajeno_uno == 403
        and ajeno_dos == 403,
        "Un empleado no puede leer "
        "el caso del otro",
    )

    estado, tablero, _ = uno.solicitud(
        "/api/estado"
    )

    ajenos = [
        caso
        for caso in tablero.get("casos", [])
        if caso.get("ajeno")
    ]

    pruebas.comprobar(
        estado == 200
        and bool(ajenos)
        and all(
            "cliente_demo" not in json.dumps(caso)
            for caso in ajenos
        ),
        "La bandeja de casos ajenos no "
        "revela identificadores privados",
    )

    intentos = [
        uno.solicitud(
            "/api/tomar",
            "POST",
            {
                "id": 3
            },
        )[0],

        uno.solicitud(
            "/api/responder",
            "POST",
            {
                "id": 3,
                "mensaje": "intruso",
            },
        )[0],

        uno.solicitud(
            "/api/cerrar",
            "POST",
            {
                "id": 3
            },
        )[0],

        uno.solicitud(
            "/api/demo/mensaje",
            "POST",
            {
                "id": 3
            },
        )[0],
    ]

    pruebas.comprobar(
        all(
            estado == 403
            for estado in intentos
        ),
        "La API bloquea tomar, responder, "
        "cerrar y simular en casos ajenos",
    )

    # ==========================================
    # 3. CSRF, COOKIES Y ENTRADAS
    # ==========================================

    sin_csrf = uno.solicitud(
        "/api/responder",
        "POST",
        {
            "id": 2,
            "mensaje": "sin csrf",
        },
        csrf="",
    )[0]

    csrf_ajeno = uno.solicitud(
        "/api/responder",
        "POST",
        {
            "id": 2,
            "mensaje": "csrf ajeno",
        },
        csrf=dos.csrf,
    )[0]

    pruebas.comprobar(
        sin_csrf == 403
        and csrf_ajeno == 403,
        "Operaciones sin CSRF o "
        "con token ajeno rechazadas",
    )

    falso = ClienteHTTP(url)

    pruebas.comprobar(
        falso.solicitud(
            "/api/estado",
            cabeceras={
                "Cookie": (
                    "panel_sesion=token_inventado"
                )
            },
        )[0] == 401,
        "Una cookie de sesion "
        "inventada no autentica",
    )

    json_lista = anonimo.solicitud(
        "/api/login",
        "POST",
        contenido_crudo=b"[]",
    )[0]

    json_malformado = anonimo.solicitud(
        "/api/login",
        "POST",
        contenido_crudo=b"{malformado",
    )[0]

    pruebas.comprobar(
        json_lista == 400
        and json_malformado == 400,
        "JSON de tipo incorrecto o "
        "malformado es rechazado",
    )

    pruebas.comprobar(
        anonimo.solicitud(
            "/api/login",
            "POST",
            contenido_crudo=(
                b"{" + b"x" * 8500
            ),
        )[0] == 400,
        "Solicitudes JSON superiores "
        "al limite son rechazadas",
    )

    cookie_valida = [
        cookie
        for cookie in uno.cookies
        if cookie.name == "panel_sesion"
    ]

    cookie_segura = False

    if cookie_valida:

        cookie = cookie_valida[0]

        cookie_segura = (
            cookie.has_nonstandard_attr(
                "HttpOnly"
            )
            and str(
                cookie.get_nonstandard_attr(
                    "SameSite"
                )
            ).lower() == "strict"
        )

    pruebas.comprobar(
        cookie_segura,
        "Cookie de sesion marcada "
        "HttpOnly y SameSite=Strict",
    )

    # ==========================================
    # 4. PRUEBA BASICA DE XSS
    # ==========================================

    # Esta prueba no ejecuta JavaScript en
    # un navegador. Verifica el contenido
    # de la API y el uso de textContent.

    payload = '<img src=x onerror=alert(1)>'

    estado, _, _ = uno.solicitud(
        "/api/responder",
        "POST",
        {
            "id": 2,
            "mensaje": payload,
        },
    )

    estado_lectura, detalle, _ = uno.solicitud(
        "/api/caso?id=2"
    )

    ultimos = (
        detalle.get("mensajes", [])
        if isinstance(detalle, dict)
        else []
    )

    pruebas.comprobar(
        estado == 200
        and estado_lectura == 200
        and bool(ultimos)
        and ultimos[-1].get("texto") == payload
        and "textContent" in codigo_panel
        and ".innerHTML" not in codigo_panel,
        "Mensajes se presentan mediante texto, "
        "no HTML (revision estatica + API)",
    )

    # ==========================================
    # 5. CIERRE DE SESION
    # ==========================================

    token_antiguo = (
        cookie_valida[0].value
        if cookie_valida
        else ""
    )

    pruebas.comprobar(
        dos.solicitud(
            "/api/estado"
        )[0] == 200,
        "La segunda sesion continua "
        "activa independientemente",
    )

    salida = uno.solicitud(
        "/api/logout",
        "POST",
        {},
    )[0]

    robada = ClienteHTTP(url)

    intento_reutilizar = robada.solicitud(
        "/api/estado",
        cabeceras={
            "Cookie": (
                "panel_sesion=" + token_antiguo
            )
        },
    )[0]

    pruebas.comprobar(
        salida == 200
        and intento_reutilizar == 401,
        "Cerrar sesion invalida la "
        "cookie anterior en el servidor",
    )

    # ==========================================
    # 6. INTENTOS REPETIDOS DE ACCESO
    # ==========================================

    # Solo ocho intentos ficticios controlados.
    # No se realiza una prueba agresiva.

    codigos = [
        anonimo.entrar(
            "empleado_1",
            "clave_fallida_" + str(indice),
        )[0]
        for indice in range(8)
    ]

    if any(
        codigo == 429
        for codigo in codigos
    ):

        pruebas.comprobar(
            True,
            "Se observo limitacion "
            "de inicios de sesion",
        )

    else:

        pruebas.pendiente(
            "No se observo limitacion tras "
            "8 intentos fallidos; verificar "
            "y agregar control anti-fuerza-bruta "
            "antes de publicar"
        )

    # ==========================================
    # 7. FUNCIONES PENDIENTES DE DESARROLLO
    # ==========================================

    pruebas.pendiente(
        "Cuentas reales, altas aprobadas "
        "por administrador, roles "
        "y desactivacion"
    )

    pruebas.pendiente(
        "Empleado establece/cambia su "
        "contraseña; hashes seguros y MFA"
    )

    pruebas.pendiente(
        "Recuperacion de contraseña mediante "
        "token temporal de un solo uso"
    )

    pruebas.pendiente(
        "Administrador: monitoreo de sesiones, "
        "presencia, casos y auditoria"
    )

    pruebas.pendiente(
        "HTTPS, sesiones persistentes "
        "y revocacion global en infraestructura"
    )

    # ==========================================
    # 8. RESULTADOS FINALES
    # ==========================================

    print()
    print("=== RESULTADO ===")

    print(
        "Comprobaciones aprobadas:",
        pruebas.aprobadas,
    )

    print(
        "Comprobaciones fallidas:",
        pruebas.fallidas,
    )

    print(
        "Pendientes/advertencias:",
        pruebas.advertencias,
    )

    if pruebas.fallidas:

        print(
            "RESULTADO: NECESITA CORRECCIONES "
            "EN CONTROLES YA IMPLEMENTADOS"
        )

    else:

        print(
            "RESULTADO: CONTROLES ACTUALES "
            "APROBADOS; AUN NO APTO "
            "PARA PRODUCCION"
        )

    return pruebas.fallidas


# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

def principal():

    print(
        "PRUEBA AISLADA DE SEGURIDAD DEL PANEL"
    )

    print(
        "No conecta a WhatsApp, no carga IA "
        "y no modifica datos reales."
    )

    print()

    with tempfile.TemporaryDirectory(
        prefix="seguridad_panel_jyp_"
    ) as temporal:

        puerto = reservar_puerto()

        proceso = None

        try:

            proceso, ruta_log = (
                iniciar_servidor_temporal(
                    temporal,
                    puerto,
                )
            )

            claves = esperar_inicio(
                proceso,
                ruta_log,
                puerto,
            )

            codigo_panel = (
                PROYECTO / "panel_empleados_demo.py"
            ).read_text(
                encoding="utf-8"
            )

            errores = probar(
                puerto,
                claves,
                codigo_panel,
            )

            if errores:
                sys.exit(1)

        finally:

            if (
                proceso is not None
                and proceso.poll() is None
            ):

                proceso.terminate()

                try:

                    proceso.wait(
                        timeout=5
                    )

                except subprocess.TimeoutExpired:

                    proceso.kill()

                    proceso.wait(
                        timeout=5
                    )


if __name__ == "__main__":
    principal()
