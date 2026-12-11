#!/usr/bin/env bash
set -euo pipefail
umask 077
snapshots=/var/lib/campusseat/backups
python3 /opt/campusseat/app/service.py backup "$snapshots/seats-$(date -u +%Y%m%dT%H%M%S%NZ).sqlite3"
find "$snapshots" -maxdepth 1 -type f -name 'seats-*.sqlite3' -mmin +1440 -delete
