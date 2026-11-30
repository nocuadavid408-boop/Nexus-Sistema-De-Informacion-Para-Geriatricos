"""
PERFIL DEL USUARIO (RF16)
Cada usuario cambia su nombre, su correo y su contraseña.
"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from core.auth import login_required
from core.security import hash_password
from core.templates import flash, render
from core.usuarios import correo_en_uso
from core.validaciones import correo_valido, password_valida
from database.connection import get_db

router = APIRouter()


def _volver(request: Request):
    return RedirectResponse(request.url_for("perfil"), status_code=303)


@router.get("/perfil", name="perfil")
async def perfil(request: Request, session=Depends(login_required)):
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM usuarios WHERE id = %s", (session["user_id"],))
            usuario = cursor.fetchone()
    finally:
        conn.close()
    return render(request, "perfil/perfil.html", {"usuario": usuario})


@router.post("/perfil")
async def actualizar_perfil(request: Request, session=Depends(login_required)):
    form = await request.form()
    nombre = (form.get("nombre") or "").strip()[:255]
    correo = (form.get("correo") or "").strip()[:255]

    if not nombre:
        flash(request, "El nombre completo es obligatorio.", "error")
        return _volver(request)
    if correo and not correo_valido(correo):
        flash(request, "El correo electrónico no es válido.", "error")
        return _volver(request)

    conn = get_db()
    try:
        if correo_en_uso(conn, correo, excluir_id=session["user_id"]):
            flash(request, "Ese correo ya está registrado en otra cuenta.", "error")
            return _volver(request)
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE usuarios SET nombre = %s, correo = %s WHERE id = %s",
                (nombre, correo or None, session["user_id"]),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    request.session["nombre"] = nombre
    flash(request, "Perfil actualizado correctamente.", "exito")
    return _volver(request)


@router.post("/perfil/password", name="perfil_password")
async def perfil_password(request: Request, session=Depends(login_required)):
    form = await request.form()
    actual = hash_password(form.get("actual", ""))
    nueva = form.get("nueva", "")
    confirmar = form.get("confirmar", "")

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT password FROM usuarios WHERE id = %s", (session["user_id"],))
            usuario = cursor.fetchone()

            if not usuario:
                flash(request, "No se encontró el usuario.", "error")
                return _volver(request)
            if usuario["password"] != actual:
                flash(request, "La contraseña actual es incorrecta.", "error")
                return _volver(request)
            if not password_valida(nueva):
                flash(request, "La nueva contraseña debe tener al menos 6 caracteres.", "error")
                return _volver(request)
            if nueva != confirmar:
                flash(request, "Las contraseñas no coinciden.", "error")
                return _volver(request)

            cursor.execute(
                "UPDATE usuarios SET password = %s WHERE id = %s",
                (hash_password(nueva), session["user_id"]),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    flash(request, "Contraseña actualizada correctamente.", "exito")
    return _volver(request)
