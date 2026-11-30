"""
Validaciones del lado del servidor que comparten las pantallas y la API.

Son funciones puras (no tocan la base de datos): reciben los datos y
devuelven los datos limpios y/o la lista de errores, con el mismo texto que
ve el usuario. Lo que sí necesita la base (documento repetido, usuario del
familiar, correo en uso) está en core/residentes.py y en cada router.
"""
import re
from datetime import date

PATRON_CORREO = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)*\.\w{2,}$")
PATRON_TELEFONO = re.compile(r"^[0-9+()\- ]{7,20}$")
PATRON_USUARIO = re.compile(r"^[A-Za-z0-9_]{4,}$")
MIN_PASSWORD = 6
EDAD_MIN, EDAD_MAX = 1, 120
TURNOS = ("Mañana", "Tarde", "Noche")


def correo_valido(correo: str) -> bool:
    return bool(PATRON_CORREO.fullmatch((correo or "").strip()))


def telefono_valido(telefono: str) -> bool:
    return bool(PATRON_TELEFONO.fullmatch((telefono or "").strip()))


def password_valida(password: str) -> bool:
    return len(password or "") >= MIN_PASSWORD


def fecha_ingreso_valida(texto, hoy: date | None = None):
    """Devuelve (fecha_iso, error). La fecha es obligatoria y no puede ser futura."""
    hoy = hoy or date.today()
    texto = (str(texto) if texto is not None else "").strip()
    if not texto:
        return None, "La fecha de ingreso es obligatoria."
    try:
        fecha = date.fromisoformat(texto)
    except ValueError:
        return None, "La fecha de ingreso no es válida."
    if fecha > hoy:
        return None, "La fecha de ingreso no puede ser posterior a hoy."
    return fecha.isoformat(), ""


def edad_valida(valor):
    """Devuelve (edad_int, error). Obligatoria, entre 1 y 120."""
    try:
        edad = int(str(valor).strip())
    except (TypeError, ValueError):
        return None, f"La edad debe ser un número entre {EDAD_MIN} y {EDAD_MAX}."
    if not EDAD_MIN <= edad <= EDAD_MAX:
        return None, f"La edad debe ser un número entre {EDAD_MIN} y {EDAD_MAX}."
    return edad, ""


def validar_residente(form, hoy: date | None = None):
    """Valida el formulario web de residentes (todos los campos con * son
    obligatorios). Devuelve (datos_limpios, errores)."""
    def txt(campo, largo):
        return (form.get(campo) or "").strip()[:largo]

    datos = {
        "nombre": txt("nombre", 255),
        "documento": txt("documento", 100),
        "habitacion": txt("habitacion", 100),
        "diagnostico": txt("diagnostico", 5000) or None,
        "medicamentos": txt("medicamentos", 5000) or None,
        "alergias": txt("alergias", 5000) or None,
        "familiar_nombre": txt("familiar_nombre", 255),
        "familiar_parentesco": txt("familiar_parentesco", 100),
        "familiar_telefono": txt("familiar_telefono", 100),
        "familiar_username": txt("familiar_username", 191) or None,
    }
    errores = []
    if len(datos["nombre"]) < 2:
        errores.append("El nombre del residente es obligatorio.")
    if len(datos["documento"]) < 3:
        errores.append("El número de documento es obligatorio (mínimo 3 caracteres).")

    datos["edad"], error = edad_valida(form.get("edad"))
    if error:
        errores.append(error)
    datos["fecha_ingreso"], error = fecha_ingreso_valida(form.get("fecha_ingreso"), hoy)
    if error:
        errores.append(error)

    if not datos["habitacion"]:
        errores.append("La habitación es obligatoria.")
    if not datos["familiar_nombre"] or not datos["familiar_parentesco"]:
        errores.append("El nombre y el parentesco del familiar responsable son obligatorios.")
    if not telefono_valido(datos["familiar_telefono"]):
        errores.append("El teléfono del familiar debe tener entre 7 y 20 dígitos.")
    return datos, errores
