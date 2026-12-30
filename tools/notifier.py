#!/usr/bin/env python3
"""Envia o briefing do dia pelos canais configurados, em cascata.

Ordem de tentativa: WhatsApp (CallMeBot) -> Telegram -> E-mail (SMTP).
O primeiro canal configurado que funcionar envia a mensagem; se falhar,
o proximo assume automaticamente. Se nenhum estiver configurado, apenas
informa e sai com codigo 0.

Variaveis de ambiente (no .env local ou nos Secrets do GitHub Actions):
  WhatsApp: WHATSAPP_PHONE, CALLMEBOT_APIKEY
  Telegram: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
  E-mail:   SMTP_USER, SMTP_PASSWORD, EMAIL_TO
            (opcionais: SMTP_HOST=smtp.gmail.com, SMTP_PORT=587, EMAIL_FROM)

Uso:
  python tools/notifier.py            # envia o ultimo briefing
  python tools/notifier.py --test     # testa todos os canais configurados
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import smtplib
import sys
import time
import urllib.parse
import urllib.request
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:
    pass

import build_site  # noqa: E402

BRAND = str(build_site.BRANDING.get("name") or "Joca")
SITE_URL = str(build_site.BRANDING.get("site_url") or "").rstrip("/")
CALLMEBOT_URL = os.environ.get("CALLMEBOT_API_URL", "https://api.callmebot.com/whatsapp.php")
WA_CHUNK = int(os.environ.get("WHATSAPP_CHUNK_CHARS", "1400"))
TG_CHUNK = 3500


# ----------------------------------------------------------------- utilidades
def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        return ""
    if len(digits) in (10, 11):
        digits = "55" + digits
    return "+" + digits


def split_text(text: str, limit: int) -> list[str]:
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


# ----------------------------------------------------------------- WhatsApp
def _callmebot_send(phone: str, apikey: str, text: str) -> str:
    params = urllib.parse.urlencode({"phone": phone, "text": text, "apikey": apikey})
    req = urllib.request.Request(
        f"{CALLMEBOT_URL}?{params}",
        headers={"User-Agent": "HorizonNotifier/1.0"},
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
    chunks = split_text(text, WA_CHUNK)
    if not chunks:
        raise RuntimeError("Mensagem vazia")
    for i, chunk in enumerate(chunks):
        _callmebot_send(phone, apikey, chunk)
        if i < len(chunks) - 1:
            time.sleep(1.5)
    return len(chunks)


# ----------------------------------------------------------------- Telegram
def send_telegram(text: str) -> int:
    token = (os.environ.get("TELEGRAM_BOT_TOKEN", "") or "").strip()
    chat_id = (os.environ.get("TELEGRAM_CHAT_ID", "") or "").strip()
    chunks = split_text(text, TG_CHUNK)
    if not chunks:
        raise RuntimeError("Mensagem vazia")
    for i, chunk in enumerate(chunks):
        data = urllib.parse.urlencode(
            {
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": "true",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=data,
            headers={"User-Agent": "HorizonNotifier/1.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace") or "{}")
        if not payload.get("ok"):
            raise RuntimeError(f"Telegram recusou: {payload.get('description', payload)}")
        if i < len(chunks) - 1:
            time.sleep(1.0)
    return len(chunks)


# ----------------------------------------------------------------- E-mail
def _send_email(subject: str, plain: str, html_body: str) -> None:
    host = (os.environ.get("SMTP_HOST", "") or "smtp.gmail.com").strip()
    port = int((os.environ.get("SMTP_PORT", "") or "587").strip())
    user = (os.environ.get("SMTP_USER", "") or "").strip()
    password = (os.environ.get("SMTP_PASSWORD", "") or "").strip()
    to_addr = (os.environ.get("EMAIL_TO", "") or user).strip()
    from_addr = (os.environ.get("EMAIL_FROM", "") or user).strip()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.set_content(plain)
    msg.add_alternative(html_body, subtype="html")

    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=45) as smtp:
            smtp.login(user, password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=45) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.send_message(msg)


def send_email_edition(ed: build_site.Edition, md_text: str) -> None:
    html_body = build_site.markdown.markdown(md_text, extensions=["extra", "sane_lists"])
    html_doc = (
        '<div style="font-family:Segoe UI,Arial,sans-serif;background:#f6f2e9;padding:24px;color:#1e1a15">'
        '<div style="max-width:700px;margin:0 auto;background:#fffdf8;border:1px solid #e4dccd;'
        'border-radius:14px;padding:26px">'
        f"{html_body}"
        f'<p style="margin-top:28px;color:#7c7467;font-size:12px">{BRAND} · briefing diário gerado localmente</p>'
        "</div></div>"
    )
    subject = f"{BRAND} — {ed.date_label} ({ed.selected} destaques)"
    _send_email(subject, md_text, html_doc)


# ----------------------------------------------------------------- canais
def configured_channels() -> list[str]:
    channels: list[str] = []
    if normalize_phone(os.environ.get("WHATSAPP_PHONE", "")) and (os.environ.get("CALLMEBOT_APIKEY", "") or "").strip():
        channels.append("whatsapp")
    if (os.environ.get("TELEGRAM_BOT_TOKEN", "") or "").strip() and (os.environ.get("TELEGRAM_CHAT_ID", "") or "").strip():
        channels.append("telegram")
    if (os.environ.get("SMTP_USER", "") or "").strip() and (os.environ.get("SMTP_PASSWORD", "") or "").strip():
        channels.append("email")
    return channels


def build_message(ed: build_site.Edition, html_mode: bool = False) -> str:
    esc = html.escape if html_mode else (lambda s: s)
    bold = (lambda s: f"<b>{esc(s)}</b>") if html_mode else (lambda s: f"*{s}*")
    lines = [bold(f"{BRAND} — {ed.date_label}")]
    if ed.lede:
        lines.append(esc(ed.lede))
    for sec in ed.sections:
        if not sec.items:
            continue
        lines.append("")
        lines.append(bold(sec.name))
        for it in sec.items:
            lines.append(f"• {esc(it.title)} — {it.score:.1f}/10")
    lines.append("")
    if SITE_URL:
        edition_url = f"{SITE_URL}/{ed.stem}.html"
        if html_mode:
            lines.append(f'<a href="{html.escape(edition_url, quote=True)}">Ler a edição completa no site ↗</a>')
        else:
            lines.append(f"Leia com detalhes no site: {edition_url}")
    else:
        lines.append("<i>Leia com detalhes no painel.</i>" if html_mode else "Leia com detalhes no painel.")
    return "\n".join(lines)


def latest_edition() -> tuple[build_site.Edition, str]:
    summaries = ROOT / "data" / "summaries"
    files = sorted(summaries.glob("horizon-*-pt.md")) or sorted(summaries.glob("horizon-*.md"))
    if not files:
        raise FileNotFoundError("Nenhum resumo encontrado em data/summaries")
    path = files[-1]
    return build_site.parse_edition(path), path.read_text(encoding="utf-8")


def run_test() -> int:
    channels = configured_channels()
    if not channels:
        print("Nenhum canal configurado (WhatsApp, Telegram ou e-mail). Nada a testar.")
        return 0
    failures = 0
    for ch in channels:
        text = f"Teste do {BRAND} ({ch}): funcionando!"
        try:
            if ch == "whatsapp":
                send_whatsapp(text)
            elif ch == "telegram":
                send_telegram(text)
            elif ch == "email":
                _send_email(
                    f"{BRAND} — teste",
                    text,
                    f"<p style='font-family:Arial,sans-serif'>{text}</p>",
                )
            print(f"[ok] {ch}: mensagem de teste enviada.")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"[erro] {ch}: {exc}")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Envia o briefing do Horizon pelos canais configurados.")
    parser.add_argument("--test", action="store_true", help="Testa todos os canais configurados")
    args = parser.parse_args()

    if args.test:
        return run_test()

    channels = configured_channels()
    if not channels:
        print("Nenhum canal de notificacao configurado (WhatsApp, Telegram ou e-mail); pulando envio.")
        return 0

    ed, md_text = latest_edition()
    message = build_message(ed)
    errors: list[str] = []
    for ch in channels:
        try:
            if ch == "whatsapp":
                n = send_whatsapp(message)
                detail = f"{n} parte(s)"
            elif ch == "telegram":
                n = send_telegram(build_message(ed, html_mode=True))
                detail = f"{n} parte(s)"
            else:
                send_email_edition(ed, md_text)
                detail = "briefing completo"
            print(f"[ok] {ch}: enviado ({detail}) — {ed.date_label}")
            return 0
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{ch}: {exc}")
            print(f"[falhou] {ch}: {exc} — tentando proximo canal...", file=sys.stderr)
    print("Nenhum canal conseguiu enviar: " + " | ".join(errors), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
