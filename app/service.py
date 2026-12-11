"""Read-only HTTP frontends and their SQLite data service."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import sqlite3
from threading import Lock
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SEAT_DB", "/var/lib/campusseat/seats.sqlite3"))
DATA_URL = os.environ.get("DATA_URL", "http://127.0.0.1:9000")
VERSION = os.environ.get("APP_VERSION", "1.0.0")
INSTANCE = os.environ.get("INSTANCE_NAME", socket.gethostname())
SAMPLE = (
    ("라온 열람실", 80, 27),
    ("누리 스터디존", 60, 38),
    ("가온 자유열람실", 120, 65),
)
COUNTS = Counter()
COUNTS_LOCK = Lock()


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS rooms (
                name TEXT PRIMARY KEY,
                capacity INTEGER NOT NULL CHECK(capacity > 0),
                occupied INTEGER NOT NULL CHECK(occupied BETWEEN 0 AND capacity),
                updated_at TEXT NOT NULL
            )""")
            db.executemany(
                "INSERT OR IGNORE INTO rooms VALUES (?, ?, ?, ?)",
                [(name, capacity, occupied, timestamp()) for name, capacity, occupied in SAMPLE],
            )


def list_rooms(path):
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT name, capacity, occupied, updated_at FROM rooms ORDER BY name")
        return [dict(row) for row in rows]


def update_room(path, name, occupied):
    with closing(sqlite3.connect(path)) as db:
        with db:
            result = db.execute(
                "UPDATE rooms SET occupied = ?, updated_at = ? WHERE name = ?",
                (occupied, timestamp(), name),
            )
            if result.rowcount != 1:
                raise ValueError(f"Unknown room: {name}")


def backup_db(path, destination):
    if destination.exists():
        raise FileExistsError(destination)
    if not path.is_file():
        raise FileNotFoundError(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".partial")
    try:
        with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(temporary)) as target:
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Backup integrity check failed")
        temporary.rename(destination)
    finally:
        temporary.unlink(missing_ok=True)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type="application/json", metric=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        if metric:
            with COUNTS_LOCK:
                COUNTS[metric, status] += 1
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.path == "/healthz":
            self.reply(200, {"status": "ok", "version": VERSION, "instance": INSTANCE})
        elif self.server.role == "data":
            self.serve_data()
        elif self.path == "/":
            self.reply(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8", "home")
        elif self.path == "/api/rooms":
            self.serve_rooms()
        elif self.path == "/metrics":
            with COUNTS_LOCK:
                samples = list(COUNTS.items())
            lines = ["# TYPE campus_app_requests_total counter"]
            lines.extend(
                f'campus_app_requests_total{{route="{route}",status="{status}"}} {count}'
                for (route, status), count in samples
            )
            self.reply(200, ("\n".join(lines) + "\n").encode(), "text/plain; version=0.0.4")
        else:
            self.reply(404, {"error": "not found"})

    def serve_data(self):
        if self.path != "/rooms":
            self.reply(404, {"error": "not found"})
            return
        try:
            rooms = list_rooms(DB_PATH)
        except sqlite3.Error:
            self.log_error("SQLite read failed")
            self.reply(503, {"error": "data unavailable"})
        else:
            self.reply(200, {"rooms": rooms})

    def serve_rooms(self):
        try:
            with urlopen(f"{DATA_URL}/rooms", timeout=0.8) as source:
                data = json.load(source)
        except (URLError, TimeoutError, ValueError):
            self.reply(503, {"error": "data unavailable"}, metric="rooms")
        else:
            self.reply(200, {**data, "version": VERSION, "instance": INSTANCE}, metric="rooms")

    def log_request(self, code="-", size="-"):
        if self.path not in ("/healthz", "/metrics"):
            super().log_request(code, size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    serve = subcommands.add_parser("serve")
    serve.add_argument("role", choices=("app", "data"))
    serve.add_argument("--bind", default="127.0.0.1")
    serve.add_argument("--port", type=int, required=True)
    subcommands.add_parser("init")
    update = subcommands.add_parser("update")
    update.add_argument("name")
    update.add_argument("occupied", type=int)
    backup = subcommands.add_parser("backup")
    backup.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.action == "init":
        init_db(DB_PATH)
    elif args.action == "update":
        update_room(DB_PATH, args.name, args.occupied)
    elif args.action == "backup":
        backup_db(DB_PATH, args.destination)
    else:
        with ThreadingHTTPServer((args.bind, args.port), Handler) as server:
            server.role = args.role
            server.serve_forever()


if __name__ == "__main__":
    main()
