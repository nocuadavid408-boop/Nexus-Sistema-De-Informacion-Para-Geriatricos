"""
Consultas sobre cuentas de usuario que comparten el registro, el perfil y
la recuperación de contraseña.
"""


def correo_en_uso(conn, correo: str, excluir_id: int | None = None) -> bool:
    """Un correo identifica una sola cuenta: la recuperación de contraseña
    envía el código al dueño de ese correo."""
    if not correo:
        return False
    with conn.cursor() as c:
        c.execute(
            "SELECT 1 FROM usuarios WHERE LOWER(correo) = LOWER(%s) AND id != %s LIMIT 1",
            (correo.strip(), excluir_id or 0),
        )
        return c.fetchone() is not None
