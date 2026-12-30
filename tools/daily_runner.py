#!/usr/bin/env python3
"""Executa o briefing diario do Horizon: coleta, site e notificacoes.

Uso:
    python tools/daily_runner.py [--quiet] [argumentos extras do horizon]

--quiet: sem console (usado pelo Agendador de Tarefas); saida gravada em data/logs/.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:
    pass

IS_WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--quiet", action="store_true")
    known, horizon_args = parser.parse_known_args()

    logs = ROOT / "data" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    log_path = logs / f"daily-{stamp}.log"
    log_file = None
    if known.quiet:
        log_file = open(log_path, "a", encoding="utf-8")

    def note(msg: str) -> None:
        line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
        if log_file:
            log_file.write(line + "\n")
            log_file.flush()
        else:
            print(line, flush=True)

    try:
        horizon = ROOT / ".venv" / "Scripts" / "horizon.exe"
        note("Executando Horizon...")
        kwargs: dict = {"cwd": str(ROOT), "env": os.environ.copy()}
        if known.quiet:
            kwargs["stdout"] = log_file
            kwargs["stderr"] = log_file
            if IS_WINDOWS:
                kwargs["creationflags"] = CREATE_NO_WINDOW
        proc = subprocess.run([str(horizon), *horizon_args], **kwargs)
        rc = proc.returncode
        note(f"Horizon terminou com codigo {rc}.")

        site_rc = 1
        if rc == 0:
            note("Atualizando o site...")
            skwargs: dict = {"cwd": str(ROOT), "env": os.environ.copy()}
            if known.quiet:
                skwargs["stdout"] = log_file
                skwargs["stderr"] = log_file
                if IS_WINDOWS:
                    skwargs["creationflags"] = CREATE_NO_WINDOW
            site_proc = subprocess.run([str(VENV_PYTHON), str(TOOLS / "build_site.py")], **skwargs)
            site_rc = site_proc.returncode
            note(f"Site atualizado (codigo {site_rc}).")

            note("Enviando notificacoes (WhatsApp -> Telegram -> e-mail)...")
            nkwargs: dict = {"cwd": str(ROOT), "env": os.environ.copy()}
            if known.quiet:
                nkwargs["stdout"] = log_file
                nkwargs["stderr"] = log_file
                if IS_WINDOWS:
                    nkwargs["creationflags"] = CREATE_NO_WINDOW
            notify_proc = subprocess.run([str(VENV_PYTHON), str(TOOLS / "notifier.py")], **nkwargs)
            note(f"Notificacoes terminaram com codigo {notify_proc.returncode}.")

        note(f"Fim da execucao. log={log_path}")
        if rc != 0:
            return rc
        return 0 if site_rc == 0 else site_rc
    finally:
        if log_file is not None:
            log_file.close()


if __name__ == "__main__":
    raise SystemExit(main())
