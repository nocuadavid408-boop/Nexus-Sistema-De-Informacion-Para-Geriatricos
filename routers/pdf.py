"""
REPORTE PDF DEL CUIDADOR (RF17)

- /pdf/cuidador ............. el cuidador descarga su propio reporte.
- /pdf/cuidador/{usuario_id}  el administrador descarga el de cualquier cuidador
                              (botón «Ver PDF» en Usuarios).

El reporte incluye los datos del cuidador y, por cada residente asignado,
sus actividades y medicamentos de hoy en adelante. El cuidador se identifica
por su cuenta (personal.usuario_id), no por el nombre. Los datos se envían a
generar_pdf.js (Node.js + PDFKit), que dibuja el archivo.
"""

import json
import os
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import FileResponse, RedirectResponse

from core.auth import admin_required, login_required
from core.fechas import etiqueta_dias
from core.itinerario import actividades_planas, listado
from core.templates import flash
from database.connection import get_db

router = APIRouter()

SCRIPT_PDF = Path(__file__).resolve().parent.parent / "generar_pdf.js"


def eliminar_archivo(ruta):
    """Elimina el PDF temporal después de enviarlo."""
    try:
        if os.path.exists(ruta):
            os.unlink(ruta)
    except OSError:
        pass


def datos_reporte(conn, usuario_id):
    """Datos del reporte de la cuenta de cuidador `usuario_id`, o None si la
    cuenta no tiene ficha de personal."""
    with conn.cursor() as c:
        c.execute(
            """
            SELECT p.id, p.nombre, COALESCE(p.correo, u.correo) AS correo,
                   p.telefono, p.turno
            FROM personal p
            JOIN usuarios u ON u.id = p.usuario_id
            WHERE p.usuario_id = %s
            ORDER BY p.activo DESC, p.id
            LIMIT 1
            """,
            (usuario_id,),
        )
        personal = c.fetchone()
        if not personal:
            return None
        c.execute(
            """
            SELECT r.*
            FROM asignaciones ag
            JOIN residentes r ON r.id = ag.residente_id
            WHERE ag.personal_id = %s
            ORDER BY r.nombre
            """,
            (personal["id"],),
        )
        residentes = c.fetchall()

    hoy = date.today()
    datos_residentes = []
    for r in residentes:
        actividades = actividades_planas(conn, r["id"], personal_id=personal["id"], desde=hoy)
        medicamentos = [
            {
                "nombre": g["nombre"],
                "dosis": g["dosis"],
                "dia": etiqueta_dias(g["dia"]),
                "horario": ", ".join(g["horas"]),
                "observaciones": g["observaciones"],
            }
            for g in listado(conn, r["id"], "medicamento", desde=hoy)
        ]
        datos_residentes.append({
            "nombre": r["nombre"],
            "documento": r["documento"],
            "edad": r["edad"],
            "habitacion": r["habitacion"],
            "diagnostico": r["diagnostico"],
            "alergias": r["alergias"],
            "actividades": actividades,
            "medicamentos": medicamentos,
        })

    return {
        "generado": hoy.isoformat(),
        "cuidador": {
            "nombre": personal["nombre"],
            "correo": personal["correo"],
            "telefono": personal["telefono"],
            "turno": personal["turno"],
        },
        "residentes": datos_residentes,
    }


def ejecutar_generador_pdf(request, background_tasks, datos, nombre_ruta_error):
    """Ejecuta generar_pdf.js y devuelve el PDF al navegador."""
    if not SCRIPT_PDF.exists():
        flash(request, "No se encontró generar_pdf.js.", "error")
        return RedirectResponse(request.url_for(nombre_ruta_error), status_code=303)

    archivo = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    ruta_pdf = archivo.name
    archivo.close()

    try:
        subprocess.run(
            ["node", str(SCRIPT_PDF), ruta_pdf],
            input=json.dumps(datos, ensure_ascii=False, default=str),
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=True,
            timeout=60,
        )
    except FileNotFoundError:
        flash(request, "No se encontró Node.js instalado en el sistema.", "error")
        eliminar_archivo(ruta_pdf)
        return RedirectResponse(request.url_for(nombre_ruta_error), status_code=303)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        print("[pdf] Error en generar_pdf.js:", getattr(error, "stderr", "") or error)
        flash(request, "Ocurrió un error al generar el PDF. Revise que se haya ejecutado «npm install».",
              "error")
        eliminar_archivo(ruta_pdf)
        return RedirectResponse(request.url_for(nombre_ruta_error), status_code=303)

    background_tasks.add_task(eliminar_archivo, ruta_pdf)
    return FileResponse(
        ruta_pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="reporte_cuidador.pdf"'},
    )


@router.get("/pdf/cuidador", name="pdf_cuidador")
async def generar_pdf_cuidador(request: Request, background_tasks: BackgroundTasks,
                               session=Depends(login_required)):
    # Cada cuidador genera solo su propio reporte; el administrador usa «Ver PDF» en Usuarios.
    if session.get("rol") != "Cuidador":
        flash(request, "Solo los cuidadores pueden generar este reporte.", "error")
        return RedirectResponse(request.url_for("dashboard"), status_code=303)

    conn = get_db()
    try:
        datos = datos_reporte(conn, session["user_id"])
    finally:
        conn.close()

    if datos is None:
        flash(request, "Tu cuenta no está vinculada a un registro de personal. "
                       "Contacta al administrador.", "error")
        return RedirectResponse(request.url_for("dashboard"), status_code=303)
    return ejecutar_generador_pdf(request, background_tasks, datos, "dashboard")


@router.get("/pdf/cuidador/{cuidador_id}", name="pdf_cuidador_admin")
async def generar_pdf_cuidador_admin(cuidador_id: int, request: Request,
                                     background_tasks: BackgroundTasks,
                                     session=Depends(admin_required)):
    conn = get_db()
    try:
        with conn.cursor() as c:
            c.execute("SELECT id FROM usuarios WHERE id = %s AND rol = 'Cuidador'", (cuidador_id,))
            existe = c.fetchone()
        datos = datos_reporte(conn, cuidador_id) if existe else None
    finally:
        conn.close()

    if not existe:
        flash(request, "El cuidador seleccionado no existe.", "error")
        return RedirectResponse(request.url_for("lista_usuarios"), status_code=303)
    if datos is None:
        flash(request, "Ese cuidador no tiene ficha de personal. Créela en Personal.", "error")
        return RedirectResponse(request.url_for("lista_usuarios"), status_code=303)
    return ejecutar_generador_pdf(request, background_tasks, datos, "lista_usuarios")
