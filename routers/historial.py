
"""
HISTORIAL DE ATENCIÓN (RF08)

Se llena solo: cada vez que alguien marca ✓ una hora en la Agenda, en el
panel del cuidador o por la API, se guarda qué se hizo, a quién, cuándo y
quién lo hizo (registrar_en_historial). Nadie puede editar un registro;
solo el administrador puede eliminarlo.
- Administrador: ve todo y puede filtrar por residente, cuidador y fechas.
- Cuidador: ve solo lo que él registró de sus residentes asignados, y puede
  filtrar por residente y fechas.
"""
from datetime import date

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from core.acceso import es_admin, filtro_nombres, nombres_del_cuidador, nombres_visibles
from core.auth import admin_required, staff_required
from core.templates import flash, render
from database.connection import get_db

router = APIRouter()


def _fecha_o_vacio(texto: str) -> str:
    try:
        return date.fromisoformat((texto or "").strip()).isoformat()
    except ValueError:
        return ""


@router.get("/historial", name="lista_historial")
async def lista_historial(
    request: Request,
    residente: str = "",
    cuidador: str = "",
    desde: str = "",
    hasta: str = "",
    session=Depends(staff_required),
):
    filtros = {
        "residente": residente.strip(),
        "cuidador": cuidador.strip() if es_admin(session) else "",
        "desde": _fecha_o_vacio(desde),
        "hasta": _fecha_o_vacio(hasta),
    }
    condiciones, params = [], []

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            if not es_admin(session):
                # El cuidador solo ve lo que él mismo registró y solo de
                # los residentes que tiene asignados hoy.
                nombres = nombres_del_cuidador(conn, session)
                donde_res, params_res = filtro_nombres(conn, session, "residente")
                condiciones.append(f"cuidador IN ({', '.join(['%s'] * len(nombres))})")
                params += nombres
                condiciones.append(donde_res)
                params += params_res

            if filtros["residente"]:
                condiciones.append("residente = %s")
                params.append(filtros["residente"])
            if filtros["cuidador"]:
                condiciones.append("cuidador = %s")
                params.append(filtros["cuidador"])
            if filtros["desde"]:
                condiciones.append("fecha >= %s")
                params.append(filtros["desde"])
            if filtros["hasta"]:
                condiciones.append("fecha <= %s")
                params.append(filtros["hasta"])

            donde = " AND ".join(condiciones) or "1 = 1"
            cursor.execute(
                f"SELECT * FROM historial WHERE {donde} ORDER BY fecha DESC, hora DESC, id DESC",
                tuple(params),
            )
            historial = cursor.fetchall()

            # Opciones de las listas de filtro.
            visibles = nombres_visibles(conn, session)
            if visibles is None:
                cursor.execute("SELECT DISTINCT residente FROM historial ORDER BY residente")
                opciones_residentes = [f["residente"] for f in cursor.fetchall()]
                cursor.execute("SELECT DISTINCT cuidador FROM historial ORDER BY cuidador")
                opciones_cuidadores = [f["cuidador"] for f in cursor.fetchall()]
            else:
                opciones_residentes = sorted(visibles)
                opciones_cuidadores = []
    finally:
        conn.close()

    return render(request, "historial/index.html", {
        "historial": historial,
        "filtros": filtros,
        "hay_filtros": any(filtros.values()),
        "opciones_residentes": opciones_residentes,
        "opciones_cuidadores": opciones_cuidadores,
    })


@router.post("/historial/eliminar/{historial_id}", name="eliminar_historial")
async def eliminar_historial(
    request: Request,
    historial_id: int,
    session=Depends(admin_required),
):
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM historial WHERE id = %s", (historial_id,))
            eliminado = cursor.rowcount > 0
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    if eliminado:
        flash(request, "Registro eliminado del historial.", "exito")
    else:
        flash(request, "No se encontró ese registro.", "error")
    return RedirectResponse(request.url_for("lista_historial"), status_code=303)


def registrar_en_historial(
    conn,
    *,
    fecha,
    hora,
    tipo,
    actividad,
    residente,
    cuidador,
):
    """
    Guarda un registro en el historial.

    La llaman la Agenda, el panel del cuidador y la API al marcar ✓
    una hora. Recibe una conexión existente y no la cierra ni
    confirma la transacción: eso le corresponde a quien la llamó.
    """
    with conn.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO historial (
                fecha,
                hora,
                tipo,
                actividad,
                residente,
                cuidador
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                fecha,
                hora,
                tipo,
                actividad,
                residente,
                cuidador or "Sin asignar",
            ),
        )
