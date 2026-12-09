#!/bin/sh
# Daily PostgreSQL dump into ./backups, keeping BACKUP_KEEP_DAYS days.
# Copy ./backups off the server regularly (e.g. rclone to cloud storage).
set -e
mkdir -p /backups
while true; do
  STAMP=$(date +%Y%m%d-%H%M%S)
  if pg_dump -Fc -f "/backups/bizzangu-$STAMP.dump"; then
    echo "Backup written: bizzangu-$STAMP.dump"
  else
    echo "Backup FAILED at $STAMP" >&2
  fi
  # Uploaded images
  tar -czf "/backups/media-$STAMP.tar.gz" -C /media . 2>/dev/null || true
  find /backups -name 'media-*.tar.gz' -mtime +"${BACKUP_KEEP_DAYS:-14}" -delete
  find /backups -name 'bizzangu-*.dump' -mtime +"${BACKUP_KEEP_DAYS:-14}" -delete
  sleep 86400
done
