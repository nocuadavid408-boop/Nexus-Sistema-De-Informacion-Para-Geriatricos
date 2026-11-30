"""
RESIDENTES (RF02)
Registrar, consultar, editar y eliminar residentes.
- Administrador: todo.
- Cuidador: solo consulta los residentes que tiene asignados.
Los datos se validan en el servidor (core/validaciones.py) y se guardan con
las mismas funciones que usa la API (core/residentes.py).
"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from core import residentes as core_residentes
from core.acceso import filtro_ids
from core.auth import admin_required, staff_required
from core.templates import flash, render
from core.validaciones import validar_residente
from database.connection import get_db

router = APIRouter()


@router.get("/residentes", name="lista_residentes")
async def lista_residentes(request: Request, session=Depends(staff_required)):
    conn = get_db()
    try:
        # El administrador ve todos; el cuidador solo los que tiene asignados.
        donde, params = filtro_ids(conn, session, "id")
        with conn.cursor() as c:
            c.execute(f"SELECT * FROM residentes WHERE {donde} ORDER BY nombre", params)
            residentes = c.fetchall()
    finally:
        conn.close()
    return render(request, "residentes/lista.html", {"residentes": residentes})


def _errores_con_bd(conn, datos, excluir_id=None):
    """Validaciones que necesitan consultar la base de datos."""
    errores = []
    if datos["documento"] and core_residentes.documento_en_uso(conn, datos["documento"], excluir_id):
        errores.append("Ya existe un residente con ese número de documento.")
    if not core_residentes.familiar_valido(conn, datos["familiar_username"]):
        errores.append(core_residentes.MENSAJE_FAMILIAR_INVALIDO)
    return errores


def _formulario_con_errores(request, form, errores, editando, residente_id=None):
    for error in errores:
        flash(request, error, "error")
    return render(request, "residentes/form.html", {
        "datos": form, "editando": editando, "residente_id": residente_id,
    })


@router.get("/residentes/registrar", name="registrar_residente")
async def registrar_residente_form(request: Request, session=Depends(admin_required)):
    return render(request, "residentes/form.html", {"datos": {}, "editando": False})


@router.post("/residentes/registrar")
async def registrar_residente_submit(request: Request, session=Depends(admin_required)):
    form = await request.form()
    datos, errores = validar_residente(form)
    conn = get_db()
    try:
        errores += _errores_con_bd(conn, datos)
        if errores:
            return _formulario_con_errores(request, form, errores, editando=False)
        core_residentes.crear(conn, datos)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    flash(request, "Residente registrado exitosamente.", "exito")
    return RedirectResponse(request.url_for("lista_residentes"), status_code=303)


@router.get("/residentes/editar/{residente_id}", name="editar_residente")
async def editar_residente_form(request: Request, residente_id: int,
                                session=Depends(admin_required)):
    conn = get_db()
    try:
        with conn.cursor() as c:
            c.execute("SELECT * FROM residentes WHERE id = %s", (residente_id,))
            residente = c.fetchone()
    finally:
        conn.close()

    if not residente:
        flash(request, "Residente no encontrado.", "error")
        return RedirectResponse(request.url_for("lista_residentes"), status_code=303)
    return render(request, "residentes/form.html", {
        "datos": dict(residente), "editando": True, "residente_id": residente_id,
    })


@router.post("/residentes/editar/{residente_id}")
async def editar_residente_submit(request: Request, residente_id: int,
                                  session=Depends(admin_required)):
    form = await request.form()
    datos, errores = validar_residente(form)
    conn = get_db()
    try:
        with conn.cursor() as c:
            c.execute("SELECT id FROM residentes WHERE id = %s", (residente_id,))
            if not c.fetchone():
                flash(request, "Residente no encontrado.", "error")
                return RedirectResponse(request.url_for("lista_residentes"), status_code=303)
        errores += _errores_con_bd(conn, datos, excluir_id=residente_id)
        if errores:
            return _formulario_con_errores(request, form, errores, editando=True,
                                           residente_id=residente_id)
        core_residentes.actualizar(conn, residente_id, datos)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    flash(request, "Residente actualizado correctamente.", "exito")
    return RedirectResponse(request.url_for("lista_residentes"), status_code=303)


# Eliminar solo con POST: un enlace o una imagen de otra página no puede borrar
# datos aunque el administrador tenga la sesión abierta.
@router.post("/residentes/eliminar/{residente_id}", name="eliminar_residente")
async def eliminar_residente(request: Request, residente_id: int,
                             session=Depends(admin_required)):
    conn = get_db()
    try:
        eliminado = core_residentes.eliminar(conn, residente_id)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    if eliminado:
        flash(request, "Residente eliminado.", "exito")
    else:
        flash(request, "Residente no encontrado.", "error")
    return RedirectResponse(request.url_for("lista_residentes"), status_code=303)
