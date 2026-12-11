#!/usr/bin/env bash
set -euo pipefail
umask 077
data_dir=/var/lib/campusseat
cd "$data_dir"
incoming=$(mktemp --tmpdir="$data_dir")
trap 'rm -f -- "$incoming"' EXIT
cat > "$incoming"
python3 - "$incoming" <<'PY'
import sqlite3
import sys
from pathlib import Path
path = Path(sys.argv[1]).resolve()
with sqlite3.connect(f"{path.as_uri()}?mode=ro&immutable=1", uri=True) as db:
    assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert db.execute("SELECT count(*) FROM rooms").fetchone()[0] > 0
PY
# Quiesce the writer and preserve the prior copy for rollback.
systemctl stop seat-backup.timer seat-backup.service seat-data.service
saved=$(mktemp -d --tmpdir="$data_dir" before-restore-XXXXXXXX)
for file in seats.sqlite3 seats.sqlite3-wal seats.sqlite3-shm; do
    [[ ! -e $file ]] || mv -- "$file" "$saved/"
done
if install -m 0600 -o campusseat -g campusseat "$incoming" seats.sqlite3 &&
   systemctl start seat-data.service &&
   curl --silent --show-error --fail --retry 3 --retry-connrefused \
        "http://$(cut -d= -f2 /etc/campusseat/data.env):9000/rooms" >/dev/null; then
    systemctl start seat-backup.timer
    printf 'restore_verified_utc=%s\n' "$(date -u +%FT%TZ)"
else
    systemctl stop seat-data.service
    rm -f seats.sqlite3 seats.sqlite3-wal seats.sqlite3-shm
    for file in "$saved"/*; do [[ ! -f $file ]] || mv -- "$file" ./; done
    systemctl start seat-data.service seat-backup.timer
    exit 1
fi
