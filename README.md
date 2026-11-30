# Nexus — Sistema de Información para Hogares Geriátricos

Nexus organiza en un solo lugar la atención diaria de un hogar geriátrico:
residentes, personal de cuidado, medicamentos y actividades programados por
día y hora, alertas automáticas con sonido, historial de atención y una
vista de solo lectura para los familiares. Tiene tres roles: Administrador,
Cuidador y Familiar.

Construido con **FastAPI** + **MySQL / MariaDB** + **Jinja2** + **Bootstrap 5**.

Proyecto del programa **Tecnólogo en Análisis y Desarrollo de Software — SENA**
(Centro de Gestión de Mercados, Logística y Tecnologías de la Información, ficha 3407184).

**Equipo Nexus:** Dilan Santiago Carreño Cardozo · Susan Valeria López Rodríguez ·
Jarek Nicolás Luque Aguirre · Joshua David Nocua Carrillo.

---

## Funcionalidades

| Módulo | Qué hace | Requisito |
|---|---|---|
| Inicio de sesión y roles | Entrada con usuario y contraseña; cada rol ve solo lo suyo; un cuidador inactivo no entra | RF01 |
| Residentes | Registrar, consultar, editar y eliminar residentes, con validación en el servidor | RF02 |
| Medicamentos | Programar un medicamento del catálogo con dosis, varias horas y varios días | RF03 |
| Agenda | Calendario mensual por residente; detalle del día, marcar ✓/✗ y observaciones del día | RF04 |
| Alertas automáticas | A la hora programada se crea la alerta y aparece una ventana con sonido | RF05 |
| Mi panel | Lo que el cuidador debe hacer hoy, ordenado por hora; se actualiza cada 30 s | RF06 |
| Personal | Fichas de los cuidadores: datos, turno, cuenta vinculada y estado activo/inactivo | RF07 |
| Historial | Registro automático de cada atención marcada, con filtros por residente, cuidador y fechas | RF08 |
| Seguimiento familiar | El familiar consulta, sin modificar nada, la información y la agenda de su residente | RF09 |
| Cierre de sesión | Desde cualquier pantalla; el botón «Atrás» no muestra información | RF10 |
| Gestión de alertas | Consultar, completar y (administrador) eliminar alertas; contador en el menú | RF11 |
| Registro de usuario | Cuidadores y familiares crean su cuenta; nadie se registra como administrador | RF12 |
| Recuperar contraseña | Código de 6 dígitos al correo, válido 10 minutos y de un solo uso | RF13 |
| Asignaciones | El administrador asigna residentes a cada cuidador | RF14 |
| Usuarios | El administrador consulta y elimina cuentas | RF15 |
| Perfil | Cada usuario cambia su nombre, correo y contraseña | RF16 |
| Reporte PDF | Reporte del cuidador con sus residentes, actividades y medicamentos | RF17 |
| API REST | API JSON documentada en `/docs`, con los mismos permisos que la web | RF18 |
| Catálogo | Medicamentos y actividades por categoría; altas desde la API | RF19 |
| Actividades | Programar una actividad del catálogo con varias horas y varios días | RF20 |
| Tablero de inicio | Totales y accesos rápidos según el rol | RF21 |

La documentación completa (requisitos, casos de prueba, plan de pruebas, plan de
respaldo y manuales) se entrega aparte de este repositorio.

---

## Tecnologías

- **Python 3.10+**, **FastAPI**, **Uvicorn** — servidor y API
- **Jinja2** + **Bootstrap 5.3** + Bootstrap Icons — pantallas (los estilos se cargan desde un CDN)
- **MySQL 8.0.16+ / MariaDB 10.4+** con **PyMySQL** — base de datos `nexus_proyecto` (15 tablas)
- **Starlette SessionMiddleware** — sesión firmada en una cookie
- **Node.js 18+** + **PDFKit** — reporte PDF (`generar_pdf.js`)

---

## Instalación rápida (Windows con XAMPP)

1. Encender **MySQL** en XAMPP e importar `database/nexus_v3.sql` en phpMyAdmin
   (crea la base `nexus_proyecto`, el catálogo y los usuarios de prueba).
2. En una consola, dentro de la carpeta `Nexus`:

   ```bash
   python -m venv venv
   venv\Scripts\activate          # Linux / Mac: source venv/bin/activate
   pip install -r requirements.txt
   npm install
   uvicorn main:app --reload
   ```

3. Abrir <http://localhost:8000> (la raíz lleva al inicio de sesión o al panel) y
   la documentación de la API en <http://localhost:8000/docs>.

Para un servidor Linux (servicio systemd, Nginx con HTTPS, variables de entorno y
respaldo automático) siga el **Manual de Instalación**; los archivos que usa están en
`deploy/` y `respaldo/`.

### Usuarios de prueba (solo para desarrollo y sustentación)

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin` | `admin123` |
| Cuidador | `cuidador` | `cuidador123` |
| Familiar | `familiar` | `familiar123` |

En producción se crea un administrador propio, se borran estas cuentas y se
define `NEXUS_DEMO=0` para que no aparezcan en la pantalla de inicio.

### Variables de configuración

Sin variables, Nexus usa los valores de XAMPP (`root` sin contraseña en `127.0.0.1:3306`).
La plantilla completa está en `deploy/nexus.env.example`.

| Variable | Por defecto | Uso |
|---|---|---|
| `NEXUS_DB_HOST` / `NEXUS_DB_PORT` | `127.0.0.1` / `3306` | Servidor MySQL |
| `NEXUS_DB_USER` / `NEXUS_DB_PASSWORD` | `root` / vacía | Usuario de MySQL |
| `NEXUS_DB_NAME` | `nexus_proyecto` | Nombre de la base |
| `NEXUS_SECRET_KEY` | clave de desarrollo | Firma de la sesión (obligatoria en el servidor) |
| `NEXUS_SESION_HORAS` | `12` | Duración de la sesión |
| `NEXUS_HTTPS_ONLY` | `0` | `1` = la cookie solo viaja por HTTPS |
| `NEXUS_DEMO` | `1` | `0` = oculta los usuarios de prueba en el login |
| `NEXUS_SMTP_HOST` / `PORT` / `USER` / `PASSWORD` / `FROM` / `TLS` | vacío / `587` | Correo de recuperación de contraseña. Sin SMTP, el código se imprime en la consola del servidor |

**Reglas del servidor:** la hora del sistema debe ser la de Colombia
(`America/Bogota`) y Uvicorn debe correr con **un solo proceso** (`--workers 1`);
si no, las alertas salen a otra hora o repetidas.

---

## Roles

- **Administrador** — acceso total: residentes, personal, asignaciones, usuarios y
  eliminación de información (programaciones, alertas, historial).
- **Cuidador** — trabaja solo con los residentes que el administrador le asignó:
  programa medicamentos y actividades, marca lo que hace, recibe alertas, ve su
  historial y descarga su reporte PDF. Si su ficha está inactiva, no puede entrar.
- **Familiar** — solo consulta la información y la agenda del residente vinculado a
  su usuario. Cualquier otra pantalla lo devuelve a su vista con un aviso.

---

## Estructura del proyecto

```
Nexus/
├── main.py                  # App FastAPI: sesión, caché, /docs, alertas en segundo plano, routers
├── requirements.txt         # Dependencias de Python
├── package.json             # Dependencia de Node.js (pdfkit) para el reporte PDF
├── generar_pdf.js           # Dibuja el reporte PDF del cuidador
├── core/                    # Lógica compartida por pantallas y API
│   ├── config.py            #   Rutas, clave de sesión, correo y parámetros (variables de entorno)
│   ├── auth.py              #   login_required / staff_required / admin_required
│   ├── acceso.py            #   Qué residentes ve cada rol (asignaciones)
│   ├── agenda.py            #   Permisos y semanas del calendario
│   ├── itinerario.py        #   Programar, leer el día, marcar ✓/✗, listar y eliminar
│   ├── residentes.py        #   Crear / editar / eliminar residentes y validar el usuario familiar
│   ├── usuarios.py          #   Correo único por cuenta
│   ├── validaciones.py      #   Validaciones del servidor (fechas, edad, correo, teléfono, contraseña)
│   ├── tasks.py             #   Alertas automáticas (revisión cada 15 s)
│   ├── email.py             #   Envío del código de recuperación por SMTP
│   ├── security.py          #   Hash de contraseñas y códigos de verificación
│   ├── fechas.py            #   Texto legible de las fechas programadas
│   └── templates.py         #   Jinja2, render() y mensajes flash
├── database/
│   ├── connection.py        # Conexión a MySQL y comprobación de tablas al arrancar
│   ├── schema.py            # python -m database.schema → ejecuta nexus_v3.sql
│   └── nexus_v3.sql         # Esquema (15 tablas) + catálogo + usuarios de prueba
├── routers/                 # Un archivo por módulo
│   ├── auth.py              #   /, /login, /registro, /logout, /password
│   ├── dashboard.py         #   Inicio
│   ├── residentes.py  medicamentos.py  horarios.py (actividades)
│   ├── agenda.py  itinerario.py        # calendario y endpoints JSON del itinerario
│   ├── personal.py  asignaciones.py  usuarios.py  perfil.py
│   ├── historial.py  notificaciones.py  familiar.py  pdf.py
│   └── api.py               #   API REST /api/v1 (documentada en /docs)
├── templates/               # Pantallas HTML (Jinja2)
├── static/                  # nexus.css, swagger.css, itinerario.js, imágenes y sonido de alerta
├── deploy/                  # nexus.env.example, nexus.service (systemd), nexus_nginx.conf
└── respaldo/                # backup_nexus.sh, restaurar_nexus.sh (Linux), backup_nexus.bat (XAMPP)
```

---

## API

`/docs` muestra la documentación Swagger generada desde el código. Para probarla:

1. `POST /api/v1/auth/login` con `admin` / `admin123` (la sesión queda en una cookie).
2. Usar **Try it out** en el resto de endpoints: residentes, catálogo e itinerario.

Sin sesión, la API responde `401`; sin permiso para la operación, `403`; con datos
inválidos, `422`.

---

## Respaldo

La base `nexus_proyecto` se respalda cada noche con `respaldo/backup_nexus.sh`
(Linux) o `respaldo/backup_nexus.bat` (XAMPP) y se conserva 30 días. Los pasos de
instalación y de recuperación están en el **Plan de Respaldo**.

---

## Limitaciones conocidas

- Las contraseñas se guardan como hash SHA-256 sin sal (no en texto plano); lo
  recomendable a futuro es bcrypt.
- No hay bloqueo tras varios intentos fallidos de inicio de sesión.
- Si el servidor está apagado justo a la hora de una alerta, esa alerta no se
  genera después.
- El historial y las alertas guardan el nombre del residente (no su id).
- Una programación no se edita: se elimina y se vuelve a crear.
- El catálogo se amplía desde la API (`/docs`); no tiene pantalla propia.
