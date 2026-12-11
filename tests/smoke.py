"""Run a local end-to-end smoke test without Terraform, Docker or a cloud account."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SERVICE = ROOT / "app/service.py"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def get(url):
    with urlopen(url, timeout=2) as response:
        return response.read()


def start(role, port, env, stack):
    process = subprocess.Popen(
        [sys.executable, str(SERVICE), "serve", role, "--port", str(port)],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )

    def stop():
        if process.poll() is None:
            process.terminate()
        process.communicate(timeout=5)

    stack.callback(stop)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(process.stderr.read().decode())
        try:
            get(f"http://127.0.0.1:{port}/healthz")
        except URLError:
            time.sleep(0.05)
        else:
            return process
    raise TimeoutError(role)


def main():
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        db = Path(temporary) / "test.sqlite3"
        snapshot = Path(temporary) / "backup.sqlite3"
        data_port = free_port()
        env = {**os.environ, "SEAT_DB": str(db), "DATA_URL": f"http://127.0.0.1:{data_port}"}
        subprocess.run([sys.executable, str(SERVICE), "init"], check=True, env=env)
        data = start("data", data_port, env, stack)
        app_port = free_port()
        start("app", app_port, {**env, "INSTANCE_NAME": "smoke-app"}, stack)
        base = f"http://127.0.0.1:{app_port}"
        health = json.loads(get(base + "/healthz"))
        assert health == {"status": "ok", "version": "1.0.0", "instance": "smoke-app"}
        assert "캠퍼스 열람실 좌석 안내" in get(base).decode()
        before = json.loads(get(base + "/api/rooms"))
        assert len(before["rooms"]) == 3
        subprocess.run([sys.executable, str(SERVICE), "backup", str(snapshot)], check=True, env=env)
        subprocess.run([sys.executable, str(SERVICE), "update", "라온 열람실", "31"], check=True, env=env)
        after = json.loads(get(base + "/api/rooms"))
        assert before["rooms"] != after["rooms"]
        with sqlite3.connect(snapshot) as connection:
            assert connection.execute(
                "SELECT occupied FROM rooms WHERE name = ?", ("라온 열람실",)
            ).fetchone() == (27,)
        metrics = get(base + "/metrics").decode()
        assert 'route="rooms",status="200"} 2' in metrics
        data.terminate()
        data.wait(timeout=5)
        try:
            get(base + "/api/rooms")
        except HTTPError as error:
            assert error.code == 503
            error.close()
        else:
            raise AssertionError("Expected 503 when data service is unavailable")
        assert json.loads(get(base + "/healthz"))["status"] == "ok"
        print("PASS: app HTML, health/version, data API, metrics, consistent backup and dependency failure")


if __name__ == "__main__":
    main()
