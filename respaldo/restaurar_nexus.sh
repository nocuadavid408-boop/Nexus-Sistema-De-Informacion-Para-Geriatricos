#!/usr/bin/env bash
# =====================================================================
# Nexus — restaurar un respaldo (Plan de Respaldo, sección 5)
#
# Uso:
#   restaurar_nexus.sh ARCHIVO.sql.gz                  -> restaura en la base de prueba nexus_restaurado
#   restaurar_nexus.sh ARCHIVO.sql.gz nexus_proyecto   -> restaura sobre la base real (pide escribir SI)
#
# Regla de oro: primero en la base de prueba, revisar, y solo después sobre la real
# (con Nexus detenido: sudo systemctl stop nexus).
# Usa las credenciales de /root/.my.cnf (igual que backup_nexus.sh).
# =====================================================================
set -euo pipefail

ARCHIVO="${1:-}"
BASE="${2:-nexus_restaurado}"

if [ -z "$ARCHIVO" ] || [ ! -f "$ARCHIVO" ]; then
    echo "Uso: $0 ARCHIVO.sql.gz [base_destino]   (por defecto: nexus_restaurado)" >&2
    echo "Copias disponibles:" >&2
    ls -lt /var/backups/nexus/diario 2>/dev/null | head -10 >&2 || true
    exit 1
fi

gzip -t "$ARCHIVO" || { echo "ERROR: el archivo está dañado." >&2; exit 1; }

if [ "$BASE" != "nexus_restaurado" ]; then
    echo "ATENCIÓN: se va a REEMPLAZAR el contenido de la base «$BASE» con $ARCHIVO."
    echo "Nexus debe estar detenido (sudo systemctl stop nexus)."
    read -r -p "Escriba SI para continuar: " RESPUESTA
    [ "$RESPUESTA" = "SI" ] || { echo "Cancelado."; exit 1; }
fi

mysql -e "CREATE DATABASE IF NOT EXISTS \`$BASE\` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
echo "Restaurando $ARCHIVO en $BASE…"
zcat "$ARCHIVO" | mysql "$BASE"

echo "Restauración terminada. Contenido de $BASE:"
mysql -t "$BASE" -e "
  SELECT 'usuarios'          AS tabla, COUNT(*) AS filas FROM usuarios
  UNION ALL SELECT 'residentes',        COUNT(*) FROM residentes
  UNION ALL SELECT 'personal',          COUNT(*) FROM personal
  UNION ALL SELECT 'itinerario_diario', COUNT(*) FROM itinerario_diario
  UNION ALL SELECT 'historial',         COUNT(*) FROM historial
  UNION ALL SELECT 'notificaciones',    COUNT(*) FROM notificaciones;"
echo "Último registro del historial:"
mysql -t "$BASE" -e "SELECT fecha, hora, residente, cuidador FROM historial ORDER BY id DESC LIMIT 1;"
