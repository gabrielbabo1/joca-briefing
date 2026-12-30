#!/usr/bin/env python3
"""Painel local do Horizon.

Serve a pasta site/ em http://127.0.0.1:8765 e expoe:
    POST /api/refresh  -> dispara o briefing (Horizon + site + WhatsApp)
    GET  /api/status   -> andamento e resultado da ultima atualizacao

Uso:
    python tools/dashboard.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TOOLS = ROOT / "tools"
LOGS = ROOT / "data" / "logs"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
HOST = "127.0.0.1"
PORT = int(os.environ.get("HORIZON_PANEL_PORT", "8765"))
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

LOCK = threading.Lock()
STATE: dict = {"proc": None, "started": 0.0, "finished": 0.0, "result": None, "error": None}


def latest_log() -> Path | None:
    if not LOGS.is_dir():
        return None
    logs = sorted(LOGS.glob("daily-*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    return logs[0] if logs else None


def log_tail(lines: int = 25) -> str:
    path = latest_log()
    if not path:
        return ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(text[-lines:])


def snapshot() -> dict:
    with LOCK:
        proc = STATE["proc"]
        if proc is not None and proc.poll() is not None:
            rc = proc.returncode
            STATE["result"] = "success" if rc == 0 else "failed"
            STATE["finished"] = time.time()
            STATE["error"] = None if rc == 0 else f"Horizon terminou com codigo {rc}"
            STATE["proc"] = None
            proc = None
        running = proc is not None
        elapsed = int(time.time() - STATE["started"]) if running else 0
        return {
            "running": running,
            "elapsed": elapsed,
            "last_result": STATE["result"],
            "last_finished": STATE["finished"] or None,
            "error": STATE["error"],
            "log_tail": log_tail() if STATE["result"] == "failed" else "",
            "server_time": time.time(),
        }


def start_refresh() -> tuple[int, dict]:
    with LOCK:
        proc = STATE["proc"]
        if proc is not None and proc.poll() is None:
            return 409, {"ok": False, "running": True, "error": "Ja existe uma atualizacao em andamento."}
        if proc is not None:
            rc = proc.returncode
            STATE["result"] = "success" if rc == 0 else "failed"
            STATE["finished"] = time.time()
            STATE["proc"] = None
        LOGS.mkdir(parents=True, exist_ok=True)
        try:
            proc = subprocess.Popen(
                [str(VENV_PY), str(TOOLS / "daily_runner.py"), "--quiet"],
                cwd=str(ROOT),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except OSError as exc:
            STATE["result"] = "failed"
            STATE["error"] = str(exc)
            STATE["finished"] = time.time()
            return 500, {"ok": False, "error": str(exc)}
        STATE["proc"] = proc
        STATE["started"] = time.time()
        STATE["finished"] = 0.0
        STATE["result"] = None
        STATE["error"] = None
        return 200, {"ok": True, "pid": proc.pid}


class PanelHandler(SimpleHTTPRequestHandler):
    server_version = "HorizonPanel/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def _json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self) -> None:
        path = self.path.split("?")[0].lower()
        if path.endswith((".html", ".js", ".css", "/")):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        allowed = {f"http://{HOST}:{PORT}", f"http://localhost:{PORT}"}
        return origin in allowed

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path == "/api/status":
            self._json(200, snapshot())
            return
        if path.startswith("/api/"):
            self._json(404, {"ok": False, "error": "not found"})
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path == "/api/refresh":
            if not self._origin_ok():
                self._json(403, {"ok": False, "error": "origem nao permitida"})
                return
            code, payload = start_refresh()
            self._json(code, payload)
            return
        self._json(404, {"ok": False, "error": "not found"})

    def log_message(self, fmt: str, *args) -> None:
        return


def ensure_site() -> None:
    if not (SITE / "index.html").is_file():
        subprocess.run([str(VENV_PY), str(TOOLS / "build_site.py")], cwd=str(ROOT), check=False)


def main() -> int:
    ensure_site()
    url = f"http://{HOST}:{PORT}/"
    try:
        server = ThreadingHTTPServer((HOST, PORT), PanelHandler)
    except OSError:
        print(f"Painel ja esta rodando em {url}")
        webbrowser.open(url)
        return 0

    def open_browser() -> None:
        time.sleep(0.6)
        webbrowser.open(url)

    if not os.environ.get("HORIZON_PANEL_NO_BROWSER"):
        threading.Thread(target=open_browser, daemon=True).start()
    print(f"Painel do Horizon em {url} (Ctrl+C para encerrar)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
