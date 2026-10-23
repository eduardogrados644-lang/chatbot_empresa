
"""Sistema demostrativo de cuentas y seguridad de J&P.

Incluye:
- Administrador inicial.
- Invitaciones autorizadas de empleados.
- Contraseñas individuales.
- Cambio y restablecimiento de contraseñas.
- Protección contra intentos repetidos.
- Sesiones, permisos y auditoría.
- Desactivación y revocación de sesiones.

Utiliza exclusivamente una base SQLite temporal.
NO está conectado al panel ni a WhatsApp.
NO es apto para producción.
"""

import hashlib
import hmac
import re
import secrets
import sqlite3
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

ITERACIONES = 350000
DURACION_SESION = 3600
DURACION_TOKEN = 900
LIMITE_INTENTOS = 5
VENTANA_INTENTOS = 600
TIEMPO_BLOQUEO = 300
TIEMPO_ACTIVIDAD = 60


class AccesoDenegado(Exception):
    """Credenciales incorrectas o sesión inválida."""


class PermisoDenegado(Exception):
    """Operación no autorizada."""


class AccesoBloqueado(Exception):
    """Demasiados intentos de acceso."""


class TokenInvalido(Exception):
    """Token inválido, vencido o utilizado."""


class SeguridadCuentas:

    def __init__(self, ruta_db):

        self.ruta_db = Path(ruta_db)

        self.ruta_db.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.bloqueo = threading.RLock()

        self._preparar_bd()

    # ==========================================
    # CONEXIÓN Y BASE DE DATOS
    # ==========================================

    @contextmanager
    def _conexion(self):

        conexion = sqlite3.connect(
            self.ruta_db,
            timeout=20,
        )

        conexion.row_factory = sqlite3.Row

        try:

            conexion.execute(
                "PRAGMA foreign_keys = ON"
            )

            with conexion:

                conexion.execute(
                    "BEGIN IMMEDIATE"
                )

                yield conexion

        finally:
            conexion.close()

    def _preparar_bd(self):

        with self.bloqueo, self._conexion() as bd:

            bd.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario TEXT UNIQUE NOT NULL,
                    nombre TEXT NOT NULL,
                    rol TEXT NOT NULL,
                    activo INTEGER NOT NULL DEFAULT 0,
                    sal BLOB,
                    clave_hash BLOB,
                    fecha_creacion REAL NOT NULL,
                    ultimo_ingreso REAL
                )
            """)

            bd.execute("""
                CREATE TABLE IF NOT EXISTS sesiones (
                    token_hash TEXT PRIMARY KEY,
                    usuario_id INTEGER NOT NULL,
                    fecha_inicio REAL NOT NULL,
                    ultima_actividad REAL NOT NULL,
                    vencimiento REAL NOT NULL,
                    revocada INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(usuario_id)
                        REFERENCES usuarios(id)
                )
            """)

            bd.execute("""
                CREATE TABLE IF NOT EXISTS tokens (
                    token_hash TEXT PRIMARY KEY,
                    usuario_id INTEGER NOT NULL,
                    tipo TEXT NOT NULL,
                    vencimiento REAL NOT NULL,
                    FOREIGN KEY(usuario_id)
                        REFERENCES usuarios(id)
                )
            """)

            bd.execute("""
                CREATE TABLE IF NOT EXISTS intentos (
                    llave TEXT PRIMARY KEY,
                    cantidad INTEGER NOT NULL,
                    inicio_ventana REAL NOT NULL,
                    bloqueado_hasta REAL NOT NULL
                )
            """)

            bd.execute("""
                CREATE TABLE IF NOT EXISTS auditoria (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha REAL NOT NULL,
                    accion TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    objetivo TEXT NOT NULL
                )
            """)

    # ==========================================
    # AUDITORÍA Y TOKENS
    # ==========================================

    def _registrar(
        self,
        bd,
        accion,
        actor,
        objetivo="",
    ):

        bd.execute(
            """
            INSERT INTO auditoria
            (fecha, accion, actor, objetivo)
            VALUES (?, ?, ?, ?)
            """,
            (
                time.time(),
                accion,
                actor,
                objetivo,
            ),
        )

    def _resumen_token(self, token):

        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    def _crear_token(
        self,
        bd,
        usuario_id,
        tipo,
    ):

        token = secrets.token_urlsafe(32)

        bd.execute(
            """
            DELETE FROM tokens
            WHERE usuario_id = ?
              AND tipo = ?
            """,
            (
                usuario_id,
                tipo,
            ),
        )

        bd.execute(
            """
            INSERT INTO tokens
            (
                token_hash,
                usuario_id,
                tipo,
                vencimiento
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                self._resumen_token(token),
                usuario_id,
                tipo,
                time.time() + DURACION_TOKEN,
            ),
        )

        return token

    # ==========================================
    # CONTRASEÑAS
    # ==========================================

    def _generar_hash(
        self,
        clave,
        sal,
    ):

        return hashlib.pbkdf2_hmac(
            "sha256",
            clave.encode("utf-8"),
            sal,
            ITERACIONES,
        )

    def _validar_clave(
        self,
        clave,
        usuario,
    ):

        if not isinstance(clave, str):
            raise TypeError(
                "La contraseña debe ser texto."
            )

        if len(clave) < 12 or len(clave) > 128:
            raise ValueError(
                "La contraseña debe tener "
                "entre 12 y 128 caracteres."
            )

        grupos = [
            any(
                caracter.islower()
                for caracter in clave
            ),
            any(
                caracter.isupper()
                for caracter in clave
            ),
            any(
                caracter.isdigit()
                for caracter in clave
            ),
            any(
                not caracter.isalnum()
                for caracter in clave
            ),
        ]

        if sum(grupos) < 3:
            raise ValueError(
                "La contraseña debe combinar "
                "al menos tres tipos de caracteres."
            )

        # No permitir incluir el nombre de usuario.
        if usuario.casefold() in clave.casefold():
            raise ValueError(
                "No incluyas el nombre de usuario "
                "dentro de la contraseña."
            )

    def _guardar_clave(
        self,
        bd,
        usuario_id,
        clave,
    ):

        sal = secrets.token_bytes(16)

        clave_hash = self._generar_hash(
            clave,
            sal,
        )

        bd.execute(
            """
            UPDATE usuarios
            SET sal = ?,
                clave_hash = ?
            WHERE id = ?
            """,
            (
                sal,
                clave_hash,
                usuario_id,
            ),
        )

    # ==========================================
    # VALIDACIÓN DE USUARIOS
    # ==========================================

    def _validar_usuario(self, usuario):

        if not isinstance(usuario, str):
            raise TypeError(
                "El usuario debe ser texto."
            )

        if not re.fullmatch(
            r"[a-z][a-z0-9_]{2,31}",
            usuario,
        ):
            raise ValueError(
                "Nombre de usuario inválido."
            )

    # ==========================================
    # ADMINISTRADOR INICIAL
    # ==========================================

    def crear_administrador_inicial(
        self,
        usuario,
        nombre,
    ):

        self._validar_usuario(usuario)

        if not isinstance(nombre, str):
            raise TypeError(
                "El nombre debe ser texto."
            )

        if not nombre.strip() or len(nombre) > 100:
            raise ValueError(
                "Nombre de administrador inválido."
            )

        with self.bloqueo, self._conexion() as bd:

            cantidad = bd.execute(
                """
                SELECT COUNT(*) AS total
                FROM usuarios
                WHERE rol = 'administrador'
                """
            ).fetchone()["total"]

            if cantidad != 0:
                raise PermisoDenegado(
                    "Ya existe una cuenta administradora."
                )

            cursor = bd.execute(
                """
                INSERT INTO usuarios
                (
                    usuario,
                    nombre,
                    rol,
                    fecha_creacion
                )
                VALUES (?, ?, 'administrador', ?)
                """,
                (
                    usuario,
                    nombre.strip(),
                    time.time(),
                ),
            )

            token = self._crear_token(
                bd,
                cursor.lastrowid,
                "activacion",
            )

            self._registrar(
                bd,
                "administrador_inicial",
                "sistema",
                usuario,
            )

            return token

    # ==========================================
    # SESIONES Y PERMISOS
    # ==========================================

    def _identificar_sesion(
        self,
        bd,
        token,
    ):

        if not isinstance(token, str) or not token:
            raise AccesoDenegado(
                "Debes iniciar sesión."
            )

        registro = bd.execute(
            """
            SELECT
                u.id,
                u.usuario,
                u.nombre,
                u.rol,
                u.activo,
                s.vencimiento
            FROM sesiones s
            JOIN usuarios u
              ON u.id = s.usuario_id
            WHERE s.token_hash = ?
              AND s.revocada = 0
            """,
            (self._resumen_token(token),),
        ).fetchone()

        ahora = time.time()

        if (
            registro is None
            or registro["activo"] != 1
            or registro["vencimiento"] <= ahora
        ):
            raise AccesoDenegado(
                "Sesión inválida o vencida."
            )

        bd.execute(
            """
            UPDATE sesiones
            SET ultima_actividad = ?
            WHERE token_hash = ?
            """,
            (
                ahora,
                self._resumen_token(token),
            ),
        )

        return registro

    def _exigir_administrador(
        self,
        bd,
        token,
    ):

        cuenta = self._identificar_sesion(
            bd,
            token,
        )

        if cuenta["rol"] != "administrador":
            raise PermisoDenegado(
                "Solo el administrador puede "
                "realizar esta operación."
            )

        return cuenta

    # ==========================================
    # INVITACIÓN DE EMPLEADOS
    # ==========================================

    def invitar_empleado(
        self,
        sesion_admin,
        usuario,
        nombre,
    ):

        self._validar_usuario(usuario)

        if not isinstance(nombre, str):
            raise TypeError(
                "El nombre debe ser texto."
            )

        if not nombre.strip() or len(nombre) > 100:
            raise ValueError(
                "Nombre de empleado inválido."
            )

        with self.bloqueo, self._conexion() as bd:

            administrador = self._exigir_administrador(
                bd,
                sesion_admin,
            )

            existente = bd.execute(
                """
                SELECT id
                FROM usuarios
                WHERE usuario = ?
                """,
                (usuario,),
            ).fetchone()

            if existente is not None:
                raise ValueError(
                    "Ya existe ese nombre de usuario."
                )

            cursor = bd.execute(
                """
                INSERT INTO usuarios
                (
                    usuario,
                    nombre,
                    rol,
                    fecha_creacion
                )
                VALUES (?, ?, 'empleado', ?)
                """,
                (
                    usuario,
                    nombre.strip(),
                    time.time(),
                ),
            )

            token = self._crear_token(
                bd,
                cursor.lastrowid,
                "activacion",
            )

            self._registrar(
                bd,
                "empleado_invitado",
                administrador["usuario"],
                usuario,
            )

            return token

    # ==========================================
    # ACTIVACIÓN Y RECUPERACIÓN
    # ==========================================

    def utilizar_token(
        self,
        token,
        nueva_clave,
    ):

        if not isinstance(token, str) or not token:
            raise TokenInvalido(
                "Código temporal inválido."
            )

        with self.bloqueo, self._conexion() as bd:

            registro = bd.execute(
                """
                SELECT
                    t.usuario_id,
                    t.tipo,
                    t.vencimiento,
                    u.usuario,
                    u.activo
                FROM tokens t
                JOIN usuarios u
                  ON u.id = t.usuario_id
                WHERE t.token_hash = ?
                """,
                (self._resumen_token(token),),
            ).fetchone()

            if (
                registro is None
                or registro["vencimiento"] <= time.time()
            ):
                raise TokenInvalido(
                    "El código venció o ya fue utilizado."
                )

            if (
                registro["tipo"] == "restablecimiento"
                and registro["activo"] != 1
            ):
                raise TokenInvalido(
                    "Esta cuenta no está activa."
                )

            self._validar_clave(
                nueva_clave,
                registro["usuario"],
            )

            self._guardar_clave(
                bd,
                registro["usuario_id"],
                nueva_clave,
            )

            if registro["tipo"] == "activacion":

                bd.execute(
                    """
                    UPDATE usuarios
                    SET activo = 1
                    WHERE id = ?
                    """,
                    (registro["usuario_id"],),
                )

            bd.execute(
                """
                UPDATE sesiones
                SET revocada = 1
                WHERE usuario_id = ?
                """,
                (registro["usuario_id"],),
            )

            bd.execute(
                """
                DELETE FROM tokens
                WHERE usuario_id = ?
                """,
                (registro["usuario_id"],),
            )

            # Eliminar intentos asociados a este
            # usuario sin utilizar patrones LIKE.
            prefijo = registro["usuario"] + "|"

            bd.execute(
                """
                DELETE FROM intentos
                WHERE substr(llave, 1, ?) = ?
                """,
                (
                    len(prefijo),
                    prefijo,
                ),
            )

            self._registrar(
                bd,
                registro["tipo"],
                registro["usuario"],
                registro["usuario"],
            )

    # ==========================================
    # INTENTOS FALLIDOS
    # ==========================================

    def _registrar_intento_fallido(
        self,
        bd,
        llave,
    ):

        ahora = time.time()

        anterior = bd.execute(
            """
            SELECT
                cantidad,
                inicio_ventana
            FROM intentos
            WHERE llave = ?
            """,
            (llave,),
        ).fetchone()

        if (
            anterior is None
            or ahora - anterior["inicio_ventana"]
            > VENTANA_INTENTOS
        ):

            cantidad = 1
            inicio = ahora

        else:

            cantidad = anterior["cantidad"] + 1
            inicio = anterior["inicio_ventana"]

        bloqueo_hasta = (
            ahora + TIEMPO_BLOQUEO
            if cantidad >= LIMITE_INTENTOS
            else 0
        )

        bd.execute(
            """
            INSERT INTO intentos
            (
                llave,
                cantidad,
                inicio_ventana,
                bloqueado_hasta
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(llave) DO UPDATE SET
                cantidad = excluded.cantidad,
                inicio_ventana = excluded.inicio_ventana,
                bloqueado_hasta = excluded.bloqueado_hasta
            """,
            (
                llave,
                cantidad,
                inicio,
                bloqueo_hasta,
            ),
        )

    # ==========================================
    # INICIO DE SESIÓN
    # ==========================================

    def iniciar_sesion(
        self,
        usuario,
        clave,
        origen="local",
    ):

        if (
            not isinstance(usuario, str)
            or not isinstance(clave, str)
            or len(clave) > 256
        ):
            raise AccesoDenegado(
                "Credenciales incorrectas."
            )

        llave = usuario + "|" + str(origen)

        bloqueado = False

        with self.bloqueo, self._conexion() as bd:

            ahora = time.time()

            intento = bd.execute(
                """
                SELECT bloqueado_hasta
                FROM intentos
                WHERE llave = ?
                """,
                (llave,),
            ).fetchone()

            if (
                intento is not None
                and intento["bloqueado_hasta"] > ahora
            ):

                bloqueado = True

                self._registrar(
                    bd,
                    "acceso_bloqueado",
                    usuario,
                )

            else:

                cuenta = bd.execute(
                    """
                    SELECT *
                    FROM usuarios
                    WHERE usuario = ?
                    """,
                    (usuario,),
                ).fetchone()

                sal = (
                    cuenta["sal"]
                    if (
                        cuenta is not None
                        and cuenta["sal"] is not None
                    )
                    else bytes(16)
                )

                calculado = self._generar_hash(
                    clave,
                    sal,
                )

                valido = (
                    cuenta is not None
                    and cuenta["activo"] == 1
                    and cuenta["clave_hash"] is not None
                    and hmac.compare_digest(
                        calculado,
                        cuenta["clave_hash"],
                    )
                )

                if not valido:

                    self._registrar_intento_fallido(
                        bd,
                        llave,
                    )

                    self._registrar(
                        bd,
                        "inicio_rechazado",
                        usuario,
                    )

                    # IMPORTANTE:
                    # No lanzar una excepción aquí.
                    # Primero debe confirmarse SQLite
                    # para conservar el intento fallido.

                else:

                    bd.execute(
                        """
                        DELETE FROM intentos
                        WHERE llave = ?
                        """,
                        (llave,),
                    )

                    token = secrets.token_urlsafe(32)

                    bd.execute(
                        """
                        INSERT INTO sesiones
                        (
                            token_hash,
                            usuario_id,
                            fecha_inicio,
                            ultima_actividad,
                            vencimiento
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            self._resumen_token(token),
                            cuenta["id"],
                            ahora,
                            ahora,
                            ahora + DURACION_SESION,
                        ),
                    )

                    bd.execute(
                        """
                        UPDATE usuarios
                        SET ultimo_ingreso = ?
                        WHERE id = ?
                        """,
                        (
                            ahora,
                            cuenta["id"],
                        ),
                    )

                    self._registrar(
                        bd,
                        "inicio_correcto",
                        usuario,
                    )

                    return token

        # Las excepciones se producen DESPUÉS
        # de confirmar la transacción SQLite.

        if bloqueado:
            raise AccesoBloqueado(
                "Demasiados intentos. "
                "Espera unos minutos."
            )

        raise AccesoDenegado(
            "Credenciales incorrectas."
        )

    # ==========================================
    # VERIFICAR Y CERRAR SESIONES
    # ==========================================

    def verificar_sesion(self, token):

        with self.bloqueo, self._conexion() as bd:

            cuenta = self._identificar_sesion(
                bd,
                token,
            )

            return {
                "id": cuenta["id"],
                "usuario": cuenta["usuario"],
                "nombre": cuenta["nombre"],
                "rol": cuenta["rol"],
            }

    def cerrar_sesion(self, token):

        with self.bloqueo, self._conexion() as bd:

            cuenta = self._identificar_sesion(
                bd,
                token,
            )

            bd.execute(
                """
                UPDATE sesiones
                SET revocada = 1
                WHERE token_hash = ?
                """,
                (self._resumen_token(token),),
            )

            self._registrar(
                bd,
                "sesion_cerrada",
                cuenta["usuario"],
            )

    # ==========================================
    # CAMBIAR CONTRASEÑA
    # ==========================================

    def cambiar_clave(
        self,
        token,
        clave_actual,
        clave_nueva,
    ):

        if not isinstance(clave_actual, str):
            raise AccesoDenegado(
                "Contraseña actual incorrecta."
            )

        with self.bloqueo, self._conexion() as bd:

            cuenta = self._identificar_sesion(
                bd,
                token,
            )

            datos = bd.execute(
                """
                SELECT sal, clave_hash
                FROM usuarios
                WHERE id = ?
                """,
                (cuenta["id"],),
            ).fetchone()

            calculado = self._generar_hash(
                clave_actual,
                datos["sal"],
            )

            if not hmac.compare_digest(
                calculado,
                datos["clave_hash"],
            ):
                raise AccesoDenegado(
                    "Contraseña actual incorrecta."
                )

            self._validar_clave(
                clave_nueva,
                cuenta["usuario"],
            )

            self._guardar_clave(
                bd,
                cuenta["id"],
                clave_nueva,
            )

            bd.execute(
                """
                UPDATE sesiones
                SET revocada = 1
                WHERE usuario_id = ?
                """,
                (cuenta["id"],),
            )

            self._registrar(
                bd,
                "clave_cambiada",
                cuenta["usuario"],
            )

    # ==========================================
    # RESTABLECIMIENTO AUTORIZADO
    # ==========================================

    def generar_restablecimiento(
        self,
        sesion_admin,
        usuario,
    ):

        with self.bloqueo, self._conexion() as bd:

            administrador = self._exigir_administrador(
                bd,
                sesion_admin,
            )

            cuenta = bd.execute(
                """
                SELECT id
                FROM usuarios
                WHERE usuario = ?
                  AND activo = 1
                """,
                (usuario,),
            ).fetchone()

            if cuenta is None:
                raise ValueError(
                    "No existe una cuenta activa "
                    "con ese usuario."
                )

            token = self._crear_token(
                bd,
                cuenta["id"],
                "restablecimiento",
            )

            self._registrar(
                bd,
                "restablecimiento_emitido",
                administrador["usuario"],
                usuario,
            )

            return token

    # ==========================================
    # DESACTIVAR EMPLEADOS
    # ==========================================

    def desactivar_empleado(
        self,
        sesion_admin,
        usuario,
    ):

        with self.bloqueo, self._conexion() as bd:

            administrador = self._exigir_administrador(
                bd,
                sesion_admin,
            )

            cuenta = bd.execute(
                """
                SELECT id, rol
                FROM usuarios
                WHERE usuario = ?
                """,
                (usuario,),
            ).fetchone()

            if (
                cuenta is None
                or cuenta["rol"] != "empleado"
            ):
                raise PermisoDenegado(
                    "Solo se pueden desactivar "
                    "cuentas de empleados."
                )

            bd.execute(
                """
                UPDATE usuarios
                SET activo = 0
                WHERE id = ?
                """,
                (cuenta["id"],),
            )

            bd.execute(
                """
                UPDATE sesiones
                SET revocada = 1
                WHERE usuario_id = ?
                """,
                (cuenta["id"],),
            )

            bd.execute(
                """
                DELETE FROM tokens
                WHERE usuario_id = ?
                """,
                (cuenta["id"],),
            )

            self._registrar(
                bd,
                "empleado_desactivado",
                administrador["usuario"],
                usuario,
            )

    # ==========================================
    # LISTADO DE PERSONAL
    # ==========================================

    def listar_personal(self, sesion_admin):

        with self.bloqueo, self._conexion() as bd:

            self._exigir_administrador(
                bd,
                sesion_admin,
            )

            ahora = time.time()

            registros = bd.execute(
                """
                SELECT
                    u.usuario,
                    u.nombre,
                    u.rol,
                    u.activo,
                    u.ultimo_ingreso,
                    MAX(s.ultima_actividad)
                        AS ultima_actividad

                FROM usuarios u

                LEFT JOIN sesiones s
                  ON s.usuario_id = u.id
                 AND s.revocada = 0
                 AND s.vencimiento > ?

                GROUP BY u.id
                ORDER BY u.id
                """,
                (ahora,),
            ).fetchall()

            personal = []

            for cuenta in registros:

                ultima = cuenta["ultima_actividad"]

                conectado = (
                    cuenta["activo"] == 1
                    and ultima is not None
                    and ahora - ultima <= TIEMPO_ACTIVIDAD
                )

                personal.append({
                    "usuario": cuenta["usuario"],
                    "nombre": cuenta["nombre"],
                    "rol": cuenta["rol"],
                    "activo": bool(cuenta["activo"]),
                    "conectado": conectado,
                    "ultimo_ingreso": (
                        cuenta["ultimo_ingreso"]
                    ),
                })

            return personal

    # ==========================================
    # CONSULTAR AUDITORÍA
    # ==========================================

    def obtener_auditoria(
        self,
        sesion_admin,
        limite=30,
    ):

        with self.bloqueo, self._conexion() as bd:

            self._exigir_administrador(
                bd,
                sesion_admin,
            )

            limite = max(
                1,
                min(int(limite), 100),
            )

            registros = bd.execute(
                """
                SELECT
                    fecha,
                    accion,
                    actor,
                    objetivo
                FROM auditoria
                ORDER BY id DESC
                LIMIT ?
                """,
                (limite,),
            ).fetchall()

            return [
                dict(registro)
                for registro in registros
            ]


# ==========================================
# FUNCIONES PARA LAS PRUEBAS
# ==========================================

def comprobar(condicion, descripcion):

    if not condicion:
        raise AssertionError(descripcion)

    print("OK:", descripcion)


def comprobar_error(
    funcion,
    excepciones,
    descripcion,
):

    try:
        funcion()

    except excepciones:
        print("OK:", descripcion)

    else:
        raise AssertionError(descripcion)


# ==========================================
# PRUEBAS COMPLETAS
# ==========================================

def ejecutar_pruebas():

    print("PRUEBAS DE CUENTAS Y ADMINISTRACION")
    print("Datos ficticios, sin panel ni WhatsApp.")
    print()

    with tempfile.TemporaryDirectory(
        prefix="jyp_seguridad_"
    ) as temporal:

        ruta = Path(temporal) / "cuentas.db"

        gestor = SeguridadCuentas(ruta)

        # CORRECCIÓN:
        # La contraseña NO debe contener
        # el nombre de usuario "administrador".

        clave_admin = "ClaveRaiz#2026Segura"

        clave_empleado = "Empleado#2026Seguro"
        clave_nueva = "EmpleadoNuevo#2026Seguro"

        # ======================================
        # 1. ADMINISTRADOR
        # ======================================

        token_admin = (
            gestor.crear_administrador_inicial(
                "administrador",
                "Administrador ficticio",
            )
        )

        gestor.utilizar_token(
            token_admin,
            clave_admin,
        )

        comprobar_error(
            lambda: gestor.utilizar_token(
                token_admin,
                clave_admin,
            ),
            TokenInvalido,
            "El código de activación no se reutiliza.",
        )

        comprobar_error(
            lambda: gestor.crear_administrador_inicial(
                "administrador2",
                "Otro administrador",
            ),
            PermisoDenegado,
            "No se crea otro administrador inicial.",
        )

        sesion_admin = gestor.iniciar_sesion(
            "administrador",
            clave_admin,
        )

        comprobar(
            gestor.verificar_sesion(
                sesion_admin
            )["rol"] == "administrador",
            "Administrador inicia sesión.",
        )

        # ======================================
        # 2. INVITACIÓN Y ACTIVACIÓN
        # ======================================

        invitacion = gestor.invitar_empleado(
            sesion_admin,
            "empleado_1",
            "Empleado ficticio 1",
        )

        comprobar_error(
            lambda: gestor.iniciar_sesion(
                "empleado_1",
                clave_empleado,
            ),
            AccesoDenegado,
            "Cuenta no activada rechaza el acceso.",
        )

        gestor.utilizar_token(
            invitacion,
            clave_empleado,
        )

        sesion_empleado = gestor.iniciar_sesion(
            "empleado_1",
            clave_empleado,
        )

        comprobar(
            gestor.verificar_sesion(
                sesion_empleado
            )["rol"] == "empleado",
            "Empleado establece su contraseña e ingresa.",
        )

        comprobar_error(
            lambda: gestor.listar_personal(
                sesion_empleado
            ),
            PermisoDenegado,
            "Empleado no puede administrar cuentas.",
        )

        # ======================================
        # 3. CAMBIO DE CONTRASEÑA
        # ======================================

        gestor.cambiar_clave(
            sesion_empleado,
            clave_empleado,
            clave_nueva,
        )

        comprobar_error(
            lambda: gestor.verificar_sesion(
                sesion_empleado
            ),
            AccesoDenegado,
            "Cambio de contraseña revoca la sesión.",
        )

        sesion_empleado = gestor.iniciar_sesion(
            "empleado_1",
            clave_nueva,
        )

        comprobar(
            bool(sesion_empleado),
            "La nueva contraseña permite ingresar.",
        )

        # ======================================
        # 4. RECUPERACIÓN
        # ======================================

        codigo = gestor.generar_restablecimiento(
            sesion_admin,
            "empleado_1",
        )

        clave_recuperada = "Recuperada#2026Segura"

        gestor.utilizar_token(
            codigo,
            clave_recuperada,
        )

        comprobar_error(
            lambda: gestor.utilizar_token(
                codigo,
                clave_recuperada,
            ),
            TokenInvalido,
            "Código de recuperación de un solo uso.",
        )

        comprobar_error(
            lambda: gestor.verificar_sesion(
                sesion_empleado
            ),
            AccesoDenegado,
            "Restablecimiento revoca sesiones antiguas.",
        )

        sesion_empleado = gestor.iniciar_sesion(
            "empleado_1",
            clave_recuperada,
        )

        # ======================================
        # 5. PROTECCIÓN CONTRA FUERZA BRUTA
        # ======================================

        for numero in range(LIMITE_INTENTOS):

            comprobar_error(
                lambda n=numero: gestor.iniciar_sesion(
                    "empleado_1",
                    f"Incorrecta#{n}",
                    origen="prueba_bloqueo",
                ),
                AccesoDenegado,
                (
                    "Intento incorrecto "
                    f"{numero + 1} rechazado."
                ),
            )

        # IMPORTANTE:
        # El sexto intento debe quedar bloqueado
        # incluso si ahora se envía la clave correcta.

        comprobar_error(
            lambda: gestor.iniciar_sesion(
                "empleado_1",
                clave_recuperada,
                origen="prueba_bloqueo",
            ),
            AccesoBloqueado,
            "Se bloquean temporalmente nuevos intentos.",
        )

        # Confirmar que SQLite guardó el bloqueo.

        with gestor.bloqueo, gestor._conexion() as bd:

            bloqueo_guardado = bd.execute(
                """
                SELECT
                    cantidad,
                    bloqueado_hasta
                FROM intentos
                WHERE llave = ?
                """,
                ("empleado_1|prueba_bloqueo",),
            ).fetchone()

        comprobar(
            bloqueo_guardado is not None
            and bloqueo_guardado["cantidad"]
            == LIMITE_INTENTOS
            and bloqueo_guardado["bloqueado_hasta"]
            > time.time(),
            "El bloqueo permanece registrado en SQLite.",
        )

        # ======================================
        # 6. SUPERVISIÓN
        # ======================================

        personal = gestor.listar_personal(
            sesion_admin
        )

        comprobar(
            len(personal) == 2,
            "Administrador puede listar el personal.",
        )

        comprobar(
            any(
                cuenta["usuario"] == "empleado_1"
                and cuenta["conectado"]
                for cuenta in personal
            ),
            "Administrador identifica empleado conectado.",
        )

        eventos = gestor.obtener_auditoria(
            sesion_admin
        )

        comprobar(
            any(
                evento["accion"] == "inicio_correcto"
                for evento in eventos
            ),
            "Se registran los inicios de sesión.",
        )

        comprobar(
            any(
                evento["accion"] == "inicio_rechazado"
                for evento in eventos
            ),
            "Se registran los intentos rechazados.",
        )

        comprobar(
            any(
                evento["accion"] == "acceso_bloqueado"
                for evento in eventos
            ),
            "Se registran los accesos bloqueados.",
        )

        # ======================================
        # 7. DESACTIVACIÓN
        # ======================================

        gestor.desactivar_empleado(
            sesion_admin,
            "empleado_1",
        )

        comprobar_error(
            lambda: gestor.verificar_sesion(
                sesion_empleado
            ),
            AccesoDenegado,
            "Empleado desactivado pierde su sesión.",
        )

        comprobar_error(
            lambda: gestor.iniciar_sesion(
                "empleado_1",
                clave_recuperada,
                origen="otro_origen",
            ),
            AccesoDenegado,
            "Empleado desactivado no puede ingresar.",
        )

        print()
        print("RESULTADO FINAL: PRUEBAS APROBADAS")
        print(
            "Base SQLite ficticia eliminada al finalizar."
        )


if __name__ == "__main__":
    ejecutar_pruebas()
