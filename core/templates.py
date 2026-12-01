"""
Configuración de Jinja2Templates y helpers de renderizado / mensajes flash.
"""

from datetime import date

from fastapi import Request
from fastapi.templating import Jinja2Templates
from jinja2 import pass_context

from core.acceso import filtro_nombres, ids_visibles
from core.config import MOSTRAR_ACCESOS_PRUEBA, STAFF_ROLES, TEMPLATES_DIR
from database.connection import get_db
from core.fechas import etiqueta_dias

templates = Jinja2Templates(directory=TEMPLATES_DIR)
# Un dato NULL de la base se muestra vacío (nunca el texto «None») en todas las pantallas.
templates.env.finalize = lambda valor: "" if valor is None else valor


def flash(request: Request, message: str, category: str = "message") -> None:
    flashes = request.session.setdefault("_flashes", [])
    flashes.append([category, message])


@pass_context
def _get_flashed_messages(context, with_categories: bool = False):
    request: Request = context["request"]
    flashes = request.session.pop("_flashes", [])
    if with_categories:
        return flashes
    return [m for _, m in flashes]


templates.env.globals["get_flashed_messages"] = _get_flashed_messages
templates.env.filters["dias_txt"] = etiqueta_dias
templates.env.globals["hoy_iso"] = lambda: date.today().isoformat()


def render(request: Request, name: str, context: dict | None = None, status_code: int = 200):
    context = context or {}
    context["session"] = request.session
    context["mostrar_accesos_prueba"] = MOSTRAR_ACCESOS_PRUEBA
    context["sin_asignaciones"] = False
    rol = request.session.get("rol")
    if rol in STAFF_ROLES and "user_id" in request.session:
        conn = get_db()
        try:
            # Cuidador sin residentes asignados: no ve nada hasta que se le asigne.
            if rol == "Cuidador":
                context["sin_asignaciones"] = not ids_visibles(conn, request.session)
            # Número de alertas pendientes para el menú (Seguimiento → Alertas).
            if "total_notificaciones_pendientes" not in context:
                donde, params = filtro_nombres(conn, request.session, "residente")
                with conn.cursor() as c:
                    c.execute(
                        f"SELECT COUNT(*) AS total FROM notificaciones "
                        f"WHERE estado = 'Pendiente' AND {donde}",
                        params,
                    )
                    context["total_notificaciones_pendientes"] = c.fetchone()["total"]
        finally:
            conn.close()
    return templates.TemplateResponse(request, name, context, status_code=status_code)
