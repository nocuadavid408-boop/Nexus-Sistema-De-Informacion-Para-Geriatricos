#!/usr/bin/env bash
# =====================================================================
# Nexus — respaldo automático de la base de datos (Plan de Respaldo, 4.1)
#
# Diario:   copia comprimida de la base -> /var/backups/nexus/diario  (30 días)
# Domingo:  además copia base + código + configuración -> semanal     (12 semanas)
#
# Se ejecuta como root (sudo crontab -e):
#   30 2 * * * /opt/nexus/respaldo/backup_nexus.sh >> /var/log/nexus_backup.log 2>&1
# La contraseña de MySQL va en /root/.my.cnf (chmod 600), nunca en este archivo:
#   [client]
#   user=nexus
#   password=LA_CONTRASEÑA
# =====================================================================
set -euo pipefail

DB_NAME="${NEXUS_DB_NAME:-nexus_proyecto}"
DESTINO="${NEXUS_BACKUP_DIR:-/var/backups/nexus}"
PROYECTO="${NEXUS_DIR:-/opt/nexus/Nexus}"
CONFIG="${NEXUS_ENV:-/etc/nexus/nexus.env}"
DIAS_DIARIO=30
DIAS_SEMANAL=84          # 12 semanas
FECHA="$(date +%Y%m%d_%H%M)"

umask 077                # los respaldos tienen datos de salud: solo root los puede leer
mkdir -p "$DESTINO/diario" "$DESTINO/semanal"

ARCHIVO="$DESTINO/diario/nexus_${FECHA}.sql.gz"
echo "[$(date '+%F %T')] Iniciando respaldo de ${DB_NAME}…"

# 1) Copia de la base (consistente, sin bloquear la aplicación)
mysqldump --single-transaction --no-tablespaces --default-character-set=utf8mb4 \
          "$DB_NAME" | gzip -9 > "$ARCHIVO"

# 2) Revisar que la copia no esté vacía ni dañada
gzip -t "$ARCHIVO"
if [ "$(stat -c %s "$ARCHIVO")" -lt 1024 ]; then
    echo "ERROR: la copia pesa menos de 1 KB; revise la conexión a MySQL." >&2
    exit 1
fi
if [ "$(zcat "$ARCHIVO" | grep -c 'CREATE TABLE `usuarios`' || true)" -lt 1 ]; then
    echo "ERROR: la copia no contiene la tabla usuarios." >&2
    exit 1
fi

# 3) Domingo: copia semanal con la base, el código y la configuración
if [ "$(date +%u)" -eq 7 ]; then
    SEMANAL="$DESTINO/semanal/nexus_semanal_${FECHA}.tar.gz"
    tar -czf "$SEMANAL" \
        --exclude='venv' --exclude='node_modules' --exclude='__pycache__' \
        -C "$(dirname "$ARCHIVO")" "$(basename "$ARCHIVO")" \
        -C "$(dirname "$PROYECTO")" "$(basename "$PROYECTO")" \
        $( [ -f "$CONFIG" ] && echo "-C $(dirname "$CONFIG") $(basename "$CONFIG")" )
    echo "Copia semanal: $SEMANAL"
fi

# 4) Borrar copias viejas
find "$DESTINO/diario"  -name 'nexus_*.sql.gz'         -mtime +"$DIAS_DIARIO"  -delete
find "$DESTINO/semanal" -name 'nexus_semanal_*.tar.gz' -mtime +"$DIAS_SEMANAL" -delete

# 5) Copia fuera del servidor (regla 3-2-1). Configurar una vez con «rclone config»
#    y quitar el # de la línea siguiente (nube = nombre del remoto configurado):
# rclone copy "$DESTINO" nube:respaldos-nexus --max-age 8d

echo "[$(date '+%F %T')] Respaldo OK: $ARCHIVO ($(du -h "$ARCHIVO" | cut -f1))"
