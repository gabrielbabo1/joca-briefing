#!/usr/bin/env python3
"""Ponte local entre o webhook do Horizon e a API CallMeBot (WhatsApp).

O Horizon envia um POST JSON para http://127.0.0.1:8766/whatsapp com {"text": "..."}.
Este relay quebra o texto em partes e chama a API do CallMeBot.

Uso:
    python tools/whatsapp_relay.py            # roda como servidor
    python tools/whatsapp_relay.py --test "oi"  # envia uma mensagem de teste
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:  # pragma: no cover - dotenv e opcional
    pass

HOST = "127.0.0.1"
PORT = int(os.environ.get("WHATSAPP_RELAY_PORT", "8766"))
CALLMEBOT_URL = os.environ.get(
    "CALLMEBOT_API_URL", "https://api.callmebot.com/whatsapp.php"
)
MAX_CHUNK = int(os.environ.get("WHATSAPP_CHUNK_CHARS", "1400"))


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        return ""
    if len(digits) in (10, 11):  # numero brasileiro sem DDI
        digits = "55" + digits
    return "+" + digits


def split_text(text: str, limit: int = MAX_CHUNK) -> list[str]:
    """Divide o texto em blocos <= limit, preferindo quebrar em linhas."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    current = ""
    for line in text.splitlines():
        while len(line) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:limit])
            line = line[limit:]
        candidate = line if not current else current + "\n" + line
        if len(candidate) <= limit:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = line
    if current:
        chunks.append(current)
    return chunks


def _callmebot_send(phone: str, apikey: str, text: str) -> str:
    params = urllib.parse.urlencode({"phone": phone, "text": text, "apikey": apikey})
    url = f"{CALLMEBOT_URL}?{params}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "HorizonWhatsAppRelay/1.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8", errors="replace").strip()
        status = resp.status
    if status != 200:
        raise RuntimeError(f"CallMeBot respondeu HTTP {status}: {body[:200]}")
    if re.search(r"(?i)\b(error|invalid|forbidden|blocked|not allowed|limit)\b", body):
        raise RuntimeError(f"CallMeBot recusou a mensagem: {body[:200]}")
    return body


def send_whatsapp(text: str) -> int:
    phone = normalize_phone(os.environ.get("WHATSAPP_PHONE", ""))
    apikey = (os.environ.get("CALLMEBOT_APIKEY", "") or "").strip()
    if not phone or not apikey:
        raise RuntimeError(
            "WHATSAPP_PHONE e CALLMEBOT_APIKEY precisam estar definidos no .env"
        )
    chunks = split_text(text)
    if not chunks:
        raise RuntimeError("Mensagem vazia")
    for i, chunk in enumerate(chunks):
        _callmebot_send(phone, apikey, chunk)
        if i < len(chunks) - 1:
            time.sleep(1.5)
    return len(chunks)


class RelayHandler(BaseHTTPRequestHandler):
    server_version = "HorizonWhatsAppRelay/1.0"

    def _json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.split("?")[0] == "/health":
            self._json(200, {"ok": True, "service": "horizon-whatsapp-relay"})
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path not in ("/whatsapp", "/"):
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(length, 500_000)) if length else b""
            ctype = (self.headers.get("Content-Type") or "").lower()
            text = ""
            if "application/json" in ctype or raw.lstrip().startswith(b"{"):
                try:
                    data = json.loads(raw.decode("utf-8", errors="replace") or "{}")
                except json.JSONDecodeError:
                    data = {}
                if isinstance(data, dict):
                    text = (
                        data.get("text")
                        or data.get("message")
                        or data.get("content")
                        or data.get("summary")
                        or ""
                    )
            if not text and raw:
                text = raw.decode("utf-8", errors="replace")
            if not text.strip():
                self._json(400, {"ok": False, "error": "campo 'text' ausente"})
                return
            chunks = send_whatsapp(text)
            self._json(200, {"ok": True, "chunks": chunks})
        except Exception as exc:  # noqa: BLE001
            print(f"[whatsapp-relay] erro: {exc}", flush=True)
            self._json(502, {"ok": False, "error": str(exc)})

    def log_message(self, fmt: str, *args) -> None:  # silencia logs de acesso
        return


def make_server(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
    ThreadingHTTPServer.allow_reuse_address = True
    return ThreadingHTTPServer((host, port), RelayHandler)


def start_relay(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
    server = make_server(host, port)
    thread = threading.Thread(target=server.serve_forever, daemon=True, name="whatsapp-relay")
    thread.start()
    return server


def main() -> int:
    parser = argparse.ArgumentParser(description="Relay Horizon -> CallMeBot (WhatsApp)")
    parser.add_argument("--test", metavar="TEXT", help="Envia uma mensagem de teste e sai")
    args = parser.parse_args()

    if args.test is not None:
        chunks = send_whatsapp(args.test)
        print(f"Mensagem enviada em {chunks} parte(s).")
        return 0

    server = make_server()
    print(f"Relay WhatsApp ouvindo em http://{HOST}:{PORT}/whatsapp", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
