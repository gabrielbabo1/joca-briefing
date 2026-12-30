#!/usr/bin/env python3
"""Envia o resumo do dia para o WhatsApp via CallMeBot.

Usado no GitHub Actions (sem relay local). Le WHATSAPP_PHONE e
CALLMEBOT_APIKEY do ambiente (ou .env, se existir). Se nao estiverem
configurados, apenas informa e sai com codigo 0.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_site  # noqa: E402
import whatsapp_relay  # noqa: E402


def build_message(ed: build_site.Edition) -> str:
    lines = [f"*Horizon — {ed.date_label}*"]
    if ed.lede:
        lines.append(ed.lede)
    for sec in ed.sections:
        if not sec.items:
            continue
        lines.append("")
        lines.append(f"*{sec.name}*")
        for it in sec.items:
            lines.append(f"• {it.title} — {it.score:.1f}/10")
    lines.append("")
    lines.append("Leia com detalhes no painel.")
    return "\n".join(lines)


def main() -> int:
    phone = whatsapp_relay.normalize_phone(whatsapp_relay.os.environ.get("WHATSAPP_PHONE", ""))
    key = (whatsapp_relay.os.environ.get("CALLMEBOT_APIKEY", "") or "").strip()
    if not phone or not key:
        print("WhatsApp nao configurado (WHATSAPP_PHONE/CALLMEBOT_APIKEY ausentes); pulando envio.")
        return 0

    summaries = ROOT / "data" / "summaries"
    files = sorted(summaries.glob("horizon-*-pt.md")) or sorted(summaries.glob("horizon-*.md"))
    if not files:
        print("Nenhum resumo encontrado para enviar.")
        return 0
    ed = build_site.parse_edition(files[-1])
    message = build_message(ed)
    chunks = whatsapp_relay.send_whatsapp(message)
    print(f"WhatsApp enviado ({chunks} parte(s)): {ed.date_label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
