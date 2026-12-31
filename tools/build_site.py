#!/usr/bin/env python3
"""Gera o site/painel do Horizon a partir dos resumos Markdown.

Uso (com o Python do ambiente do Horizon):
    .venv\\Scripts\\python.exe tools\\build_site.py
    .venv\\Scripts\\python.exe tools\\build_site.py --open

Saída: pasta `site/` com index.html (busca/filtros/salvos), uma página por
briefing, style.css, app.js e search-index.js. Funciona offline via file://
e também no painel local (tools/dashboard.py).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import webbrowser
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("Dependencia 'markdown' nao encontrada. Rode usando o Python do Horizon (.venv).")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SUMMARIES = ROOT / "data" / "summaries"
DEFAULT_SITE = ROOT / "site"

MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
          "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
WEEKDAYS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
            "sexta-feira", "sábado", "domingo"]

BRANDING_FILE = ROOT / "data" / "branding.json"
DEFAULT_BRANDING = {
    "name": "Farol",
    "tagline": "Seu briefing diário",
    "description": "Notícias filtradas e resumidas por IA, salvas no seu computador.",
}


def load_branding() -> dict:
    data = dict(DEFAULT_BRANDING)
    try:
        data.update(json.loads(BRANDING_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return data


BRANDING = load_branding()
SITE_NAME = str(BRANDING.get("name") or "Farol").strip()
SITE_TAGLINE = str(BRANDING.get("tagline") or DEFAULT_BRANDING["tagline"]).strip()
SITE_DESCRIPTION = str(BRANDING.get("description") or DEFAULT_BRANDING["description"]).strip()
SITE_CHAT_PROXY = str(BRANDING.get("chat_proxy") or "").strip()

CURATED_REPOS = [
    {"name": "AdGuard Home", "repo": "AdguardTeam/AdGuardHome", "category": "Rede",
     "desc": "DNS com bloqueio de anúncios e rastreadores para toda a casa, com painel de estatísticas.",
     "why": "Protege todos os aparelhos da rede de uma vez, sem instalar nada em cada um."},
    {"name": "Tailscale", "repo": "tailscale/tailscale", "category": "Rede",
     "desc": "VPN mesh para acessar seus aparelhos e o painel local de qualquer lugar.",
     "why": "Sem abrir portas no roteador; plano pessoal gratuito e configuração em minutos."},
    {"name": "LocalSend", "repo": "localsend/localsend", "category": "Arquivos",
     "desc": "Envio de arquivos direto entre PC, celular e Mac, pela rede local, sem nuvem.",
     "why": "Um AirDrop universal e multiplataforma para o dia a dia."},
    {"name": "Syncthing", "repo": "syncthing/syncthing", "category": "Arquivos",
     "desc": "Sincronização contínua e criptografada de pastas entre seus aparelhos.",
     "why": "Mantém documentos iguais no PC e no celular sem depender de servidor de terceiros."},
    {"name": "Immich", "repo": "immich-app/immich", "category": "Fotos",
     "desc": "Alternativa self-hosted ao Google Photos, com backup automático do celular.",
     "why": "Suas fotos ficam no seu servidor, com busca, álbuns e reconhecimento facial."},
    {"name": "Paperless-ngx", "repo": "paperless-ngx/paperless-ngx", "category": "Documentos",
     "desc": "Digitaliza, faz OCR e organiza documentos com busca por conteúdo.",
     "why": "Encontra qualquer contrato, nota ou petição pelo texto em segundos."},
    {"name": "Stirling PDF", "repo": "Stirling-Tools/Stirling-PDF", "category": "Documentos",
     "desc": "Canivete suíço local para juntar, dividir, comprimir, assinar e aplicar OCR em PDFs.",
     "why": "Evita subir arquivos para sites de terceiros e resolve tudo pelo navegador."},
    {"name": "Microsoft PowerToys", "repo": "microsoft/PowerToys", "category": "Produtividade",
     "desc": "Utilitários para Windows: organizar janelas, renomear em lote, extrair texto de imagens e mais.",
     "why": "Ganhe atalhos e ferramentas que fazem falta no Windows original."},
    {"name": "Home Assistant", "repo": "home-assistant/core", "category": "Casa",
     "desc": "Automação residencial local e privada para luzes, tomadas, câmeras e sensores.",
     "why": "Controla a casa sem depender da nuvem dos fabricantes."},
    {"name": "Jellyfin", "repo": "jellyfin/jellyfin", "category": "Mídia",
     "desc": "Servidor de mídia livre para músicas e filmes na sua rede.",
     "why": "Alternativa aberta ao Plex, sem assinatura."},
    {"name": "RustDesk", "repo": "rustdesk/rustdesk", "category": "Rede",
     "desc": "Acesso remoto ao computador, alternativa aberta ao TeamViewer.",
     "why": "Ajuda a família à distância e acessa o seu PC de fora."},
    {"name": "ShareX", "repo": "ShareX/ShareX", "category": "Produtividade",
     "desc": "Captura e compartilhamento de tela avançados para Windows.",
     "why": "Prints, GIFs e uploads automatizados com fluxos configuráveis."},
    {"name": "KeePassXC", "repo": "keepassxreboot/keepassxc", "category": "Segurança",
     "desc": "Gerenciador de senhas local e multiplataforma com integração ao navegador.",
     "why": "Guarda suas senhas criptografadas no seu PC, sem nuvem obrigatória."},
]

FILE_RE = re.compile(r"^horizon-(\d{4})-(\d{2})-(\d{2})(?:-([a-zA-Z-]+))?$")
SECTION_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.M)
ANCHOR_RE = re.compile(r'^<a id="(item-[^"]+)"></a>[ \t]*$', re.M)
ITEM_HEAD_RE = re.compile(r"^###[ \t]+\[(.+?)\]\((https?://[^\s)]+)\)[ \t]*(?:⭐️?[ \t]*([\d.]+)[ \t]*/[ \t]*10)?", re.M)
TAGS_LINE_RE = re.compile(r"^\*\*Tags\*\*:[ \t]*(.+?)[ \t]*$", re.M)
SOURCE_LINE_RE = re.compile(r"^([a-z_]+)[ \t]*·[ \t]*(.+?)[ \t]*·[ \t]*(.+?)[ \t]*$", re.M)
LEDE_RE = re.compile(r"^>[ \t]*(.+?)[ \t]*$", re.M)
H1_RE = re.compile(r"^#[ \t]+(.+?)[ \t]*$", re.M)
TOTAL_RE = re.compile(r"(?:From|De)[ \t]+(\d+)[ \t]+(?:items|itens)")
OLD_LEDE_RE = re.compile(r"^From (\d+) items, (\d+) important content pieces were selected$")


@dataclass
class Item:
    anchor: str
    title: str
    url: str
    score: float
    source: str
    source_time: str
    tags: list[str] = field(default_factory=list)
    body_html: str = ""
    plain: str = ""
    snippet: str = ""
    read_min: int = 1


@dataclass
class Section:
    name: str
    items: list[Item] = field(default_factory=list)


@dataclass
class Edition:
    stem: str
    date: date | None
    date_label: str
    weekday: str
    lang: str
    lede: str
    total: int
    selected: int
    read_min: int
    sections: list[Section] = field(default_factory=list)

    def all_items(self) -> list[Item]:
        return [it for s in self.sections for it in s.items]


def pretty_date(d: date) -> str:
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}"


def parse_stem(stem: str) -> tuple[date | None, str]:
    m = FILE_RE.match(stem)
    if not m:
        return None, ""
    y, mo, d = (int(x) for x in m.groups()[:3])
    lang = (m.group(4) or "").upper()
    try:
        return date(y, mo, d), lang
    except ValueError:
        return None, lang


def score_class(value: float) -> str:
    if value >= 8.0:
        return "score-high"
    if value >= 6.5:
        return "score-mid"
    return "score-low"


def strip_markdown(md_text: str) -> str:
    text = re.sub(r"<details>.*?</details>", " ", md_text, flags=re.S | re.I)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[*_`>#~]", "", text)
    text = text.replace("「", "").replace("」", "")
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def shorten(text: str, limit: int = 190) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,.;:") + "…"


def render_item_body(md_text: str) -> str:
    md_text = re.sub(r"(\*\*[^\n*]+\*\*)\n(?=\d+\.)", r"\1\n\n", md_text)
    body = markdown.markdown(md_text, extensions=["extra", "sane_lists"])
    body = re.sub(
        r'<a href="(https?://[^"]+)"',
        r'<a href="\1" target="_blank" rel="noopener"',
        body,
    )
    return body.strip()


def parse_edition(md_path: Path) -> Edition:
    text = md_path.read_text(encoding="utf-8")
    d, lang = parse_stem(md_path.stem)

    sections_iter = list(SECTION_RE.finditer(text))
    header_text = text[: sections_iter[0].start()] if sections_iter else text

    m = H1_RE.search(header_text)
    title = html.unescape(m.group(1)) if m else md_path.stem
    m = LEDE_RE.search(header_text)
    lede = m.group(1).strip() if m else ""
    old = OLD_LEDE_RE.match(lede)
    if old:
        lede = f"De {old.group(1)} itens, {old.group(2)} conteúdos importantes foram selecionados"
    total = 0
    m = TOTAL_RE.search(lede) or TOTAL_RE.search(title)
    if m:
        total = int(m.group(1))

    sections: list[Section] = []
    for idx, sec_match in enumerate(sections_iter):
        name = sec_match.group(1).strip()
        start = sec_match.end()
        end = sections_iter[idx + 1].start() if idx + 1 < len(sections_iter) else len(text)
        sec_text = text[start:end]
        anchors = list(ANCHOR_RE.finditer(sec_text))
        section = Section(name=name)
        for j, am in enumerate(anchors):
            a_start = am.end()
            a_end = anchors[j + 1].start() if j + 1 < len(anchors) else len(sec_text)
            chunk = sec_text[a_start:a_end]
            chunk = chunk.lstrip("\r\n")
            hm = ITEM_HEAD_RE.match(chunk)
            if not hm:
                continue
            item_title = html.unescape(re.sub(r"\\([\\`*_{}\[\]()#+\-.!])", r"\1", hm.group(1))).strip()
            item_url = hm.group(2).strip()
            try:
                score = float(hm.group(3)) if hm.group(3) else 0.0
            except ValueError:
                score = 0.0
            rest = chunk[hm.end():]
            rest = re.sub(r"^[ \t]*\r?\n", "", rest)

            source_kind = source_name = source_time = ""
            sm = SOURCE_LINE_RE.search(rest)
            if sm:
                source_kind, source_name, source_time = (g.strip() for g in sm.groups())
                rest = rest[: sm.start()] + rest[sm.end():]

            tags: list[str] = []
            tm = TAGS_LINE_RE.search(rest)
            if tm:
                tags = [t.strip() for t in re.findall(r"`([^`]+)`", tm.group(1))]
                rest = rest[: tm.start()] + rest[tm.end():]

            rest = re.sub(r"\n[ \t]*-{3,}[ \t]*\s*$", "", rest)
            rest = rest.strip()
            body_html = render_item_body(rest)
            plain = strip_markdown(rest)
            words = len(plain.split())
            item = Item(
                anchor=am.group(1),
                title=item_title,
                url=item_url,
                score=score,
                source=source_name or source_kind or "fonte",
                source_time=source_time,
                tags=tags,
                body_html=body_html,
                plain=plain,
                snippet=shorten(plain),
                read_min=max(1, round(words / 200)),
            )
            section.items.append(item)
        if section.items:
            sections.append(section)

    selected = sum(len(s.items) for s in sections)
    if not total:
        total = selected
    words_total = sum(len(it.plain.split()) for s in sections for it in s.items)
    read_min = max(1, round(words_total / 200))
    date_label = pretty_date(d) if d else md_path.stem
    weekday = WEEKDAYS[d.weekday()] if d else ""
    return Edition(
        stem=md_path.stem,
        date=d,
        date_label=date_label,
        weekday=weekday,
        lang=lang,
        lede=lede,
        total=total,
        selected=selected,
        read_min=read_min,
        sections=sections,
    )


def render_item_card(ed: Edition, it: Item) -> str:
    item_id = f"{ed.stem}#{it.anchor}"
    cls = score_class(it.score)
    source_line = (
        f'<span class="item-source">{html.escape(it.source)}</span>'
        if it.source
        else ""
    )
    tags_html = ""
    if it.tags:
        chips = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in it.tags)
        tags_html = f'<p class="tags"><span class="tags-label">Tags</span> {chips}</p>'
    body = it.body_html
    if tags_html:
        body = f"{body}\n{tags_html}"
    return (
        f'<article class="item" id="{html.escape(it.anchor)}" data-item="{html.escape(item_id)}">'
        '<header class="item-head">'
        '<div class="item-meta-row">'
        f'<span class="score {cls}" title="Nota de relevância">{it.score:.1f}</span>'
        f"{source_line}"
        f'<span class="item-read">{it.read_min} min</span>'
        f'<button type="button" class="ask-btn" data-ask="{html.escape(item_id)}" '
        f'title="Conversar com a IA sobre este tópico">✦ <span>Perguntar ao Joca</span></button>'
        f'<button type="button" class="save-btn" data-save="{html.escape(item_id)}" '
        f'aria-pressed="false" title="Salvar para ler depois">☆ <span>Salvar</span></button>'
        "</div>"
        f'<h3><a href="{html.escape(it.url, quote=True)}" target="_blank" rel="noopener">'
        f"{html.escape(it.title)}</a></h3>"
        "</header>"
        f'<div class="item-body">{body}</div>'
        "</article>"
    )


def render_toc(ed: Edition) -> str:
    cols = []
    for sec in ed.sections:
        lis = []
        for it in sec.items:
            cls = score_class(it.score)
            lis.append(
                f'<li><a href="#{html.escape(it.anchor)}">{html.escape(it.title)}</a> '
                f'<span class="score {cls}" title="Nota de relevância">{it.score:.1f}</span></li>'
            )
        cols.append(
            f'<div class="toc-col"><p class="toc-group">{html.escape(sec.name)}</p>'
            f'<ol>{"".join(lis)}</ol></div>'
        )
    return (
        '<aside class="toc">'
        '<p class="toc-title">Nesta edição</p>'
        f'<div class="toc-cols">{"".join(cols)}</div>'
        "</aside>"
    )


def build_digest_page(ed: Edition, site_dir: Path, newer: Edition | None, older: Edition | None) -> None:
    body_parts = [render_toc(ed)]
    for sec in ed.sections:
        body_parts.append(f"<h2>{html.escape(sec.name)}</h2>")
        for it in sec.items:
            body_parts.append(render_item_card(ed, it))

    meta_bits = [f"{ed.selected} destaques"]
    if ed.total and ed.total != ed.selected:
        meta_bits.append(f"{ed.total} itens coletados")
    meta_bits.append(f"~{ed.read_min} min de leitura")

    hero = (
        '<div class="digest-hero">'
        '<a class="back" href="index.html">← Todas as edições</a>'
        f'<p class="eyebrow">Briefing diário' + (f' · {html.escape(ed.weekday)}' if ed.weekday else "") + "</p>"
        f"<h1>{html.escape(ed.date_label)}</h1>"
        + (f'<p class="lede">{html.escape(ed.lede)}</p>' if ed.lede else "")
        + f'<div class="hero-meta"><span>{html.escape(" · ".join(meta_bits))}</span>'
        '<button class="ghost-btn" id="print-btn" type="button">Imprimir / PDF</button></div>'
        "</div>"
    )

    nav = ['<nav class="edition-nav" aria-label="Outras edições">']
    if newer:
        nav.append(
            f'<a class="nav-card" href="{html.escape(newer.stem)}.html">'
            f'<span class="nav-label">← Mais recente</span>'
            f'<span class="nav-title">{html.escape(newer.date_label)}</span></a>'
        )
    else:
        nav.append('<span class="nav-card nav-empty"></span>')
    if older:
        nav.append(
            f'<a class="nav-card nav-next" href="{html.escape(older.stem)}.html">'
            f'<span class="nav-label">Anterior →</span>'
            f'<span class="nav-title">{html.escape(older.date_label)}</span></a>'
        )
    else:
        nav.append('<span class="nav-card nav-empty"></span>')
    nav.append("</nav>")

    content = (
        hero
        + f'<div class="digest-body">{"".join(body_parts)}</div>'
        + "".join(nav)
    )
    page = render_page(
        title=f"{SITE_NAME} — {ed.date_label}",
        description=ed.lede or SITE_DESCRIPTION,
        content=content,
        is_digest=True,
        active="painel",
    )
    (site_dir / f"{ed.stem}.html").write_text(page, encoding="utf-8")


def nav_html(active: str) -> str:
    items = [("painel", "index.html", "Painel"), ("repos", "repositorios.html", "Repositórios")]
    return "".join(
        f'<a href="{href}"' + (' class="is-active"' if key == active else "") + f">{label}</a>"
        for key, href, label in items
    )


def render_page(
    title: str,
    description: str,
    content: str,
    is_digest: bool = False,
    active: str = "painel",
) -> str:
    page = PAGE_TEMPLATE.replace("__TITLE__", html.escape(title))
    page = page.replace("__DESCRIPTION__", html.escape(description, quote=True))
    page = page.replace("__CONTENT__", content)
    page = page.replace("__PAGE_CLASS__", "digest-page" if is_digest else "index-page")
    page = page.replace("__BRAND__", html.escape(SITE_NAME))
    page = page.replace("__NAV__", nav_html(active))
    joca_cfg = json.dumps({"chatProxy": SITE_CHAT_PROXY, "model": "gemini-3.5-flash-lite"})
    page = page.replace("__JOCA_CONFIG__", joca_cfg)
    return page


def is_repo_item(it: Item) -> bool:
    return it.anchor.startswith("item-github-trending-")


def render_repo_card_html(ed: Edition, it: Item) -> str:
    item_id = f"{ed.stem}#{it.anchor}"
    cls = score_class(it.score)
    tags_html = ""
    if it.tags:
        chips = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in it.tags)
        tags_html = f'<span class="result-tags">{chips}</span>'
    href = f"{html.escape(ed.stem)}.html#{html.escape(it.anchor)}"
    return (
        '<div class="result-row">'
        f'<a class="result-card" href="{href}">'
        '<div class="result-top">'
        f'<span class="result-date">{html.escape(ed.date_label)}</span>'
        '<span class="result-profile">GitHub</span>'
        f'<span class="score {cls}">{it.score:.1f}</span>'
        "</div>"
        f"<h3>{html.escape(it.title)}</h3>"
        f"<p>{html.escape(it.snippet)}</p>"
        '<div class="result-foot">'
        f'<span class="result-source">{html.escape(it.source)} &middot; {it.read_min} min</span>'
        f"{tags_html}</div></a>"
        f'<button type="button" class="save-btn" data-save="{html.escape(item_id)}" '
        'aria-pressed="false">☆ <span>Salvar</span></button>'
        "</div>"
    )


def build_repos_page(editions: list[Edition], site_dir: Path) -> None:
    repo_items: list[tuple[Edition, Item]] = [
        (ed, it) for ed in editions for it in ed.all_items() if is_repo_item(it)
    ]
    if repo_items:
        cards_html = "".join(render_repo_card_html(ed, it) for ed, it in repo_items)
    else:
        cards_html = (
            '<p class="empty-state">Nenhum repositório coletado ainda. '
            "Eles aparecem aqui depois da próxima execução do briefing com o GitHub Trending ativo.</p>"
        )
    curated_html = "".join(
        '<article class="curated-card">'
        f'<div class="curated-top"><span class="curated-cat">{html.escape(r["category"])}</span>'
        f'<a class="curated-link" href="https://github.com/{html.escape(r["repo"])}" target="_blank" rel="noopener">{html.escape(r["repo"])} ↗</a></div>'
        f'<h3><a href="https://github.com/{html.escape(r["repo"])}" target="_blank" rel="noopener">{html.escape(r["name"])}</a></h3>'
        f'<p>{html.escape(r["desc"])}</p>'
        f'<p class="curated-why">{html.escape(r["why"])}</p>'
        "</article>"
        for r in CURATED_REPOS
    )
    content = (
        '<div class="index-hero repo-hero">'
        '<p class="eyebrow">GitHub</p>'
        "<h1>Repositórios</h1>"
        f'<p class="lede">{html.escape(SITE_DESCRIPTION)} Aqui ficam os projetos em alta que apareceram nos briefings e uma seleção fixa de repositórios úteis para o dia a dia.</p>'
        '<div class="stats">'
        f'<div class="stat"><strong>{len(repo_items)}</strong><span>em alta</span></div>'
        f'<div class="stat"><strong>{len(CURATED_REPOS)}</strong><span>para o dia a dia</span></div>'
        "</div>"
        "</div>"
        '<section class="repo-section" aria-label="Repositórios em alta">'
        '<div class="section-head"><h2>Em alta no GitHub</h2></div>'
        '<p class="section-note">Coletados dos gráficos diário e semanal do GitHub Trending a cada briefing; pontuados pela utilidade.</p>'
        '<div class="search-row">'
        '<input id="repo-search" type="search" placeholder="Buscar repositório, linguagem, tag…" autocomplete="off" aria-label="Buscar repositórios">'
        "</div>"
        '<div id="repo-tags" class="chips" role="group" aria-label="Filtrar repositórios por tag"></div>'
        '<p id="repo-status" class="search-status" hidden></p>'
        f'<div id="repo-results" class="results">{cards_html}</div>'
        "</section>"
        '<section class="repo-section" aria-label="Úteis para o dia a dia">'
        '<div class="section-head"><h2>Úteis para o dia a dia</h2></div>'
        '<p class="section-note">Seleção curada de projetos consolidados, independente do que está em alta hoje.</p>'
        f'<div class="curated-grid">{curated_html}</div>'
        "</section>"
    )
    page = render_page(
        title=f"{SITE_NAME} — Repositórios",
        description="Repositórios em alta no GitHub e seleção de projetos úteis para o dia a dia.",
        content=content,
        active="repos",
    )
    (site_dir / "repositorios.html").write_text(page, encoding="utf-8")


def build_index(editions: list[Edition], site_dir: Path) -> None:
    total_items = sum(ed.selected for ed in editions)
    sources = {it.source for ed in editions for it in ed.all_items() if it.source}
    stats = (
        '<div class="stats">'
        f'<div class="stat"><strong>{len(editions)}</strong><span>ediç{"ão" if len(editions) == 1 else "ões"}</span></div>'
        f'<div class="stat"><strong>{total_items}</strong><span>destaques</span></div>'
        f'<div class="stat"><strong>{len(sources)}</strong><span>fontes</span></div>'
        "</div>"
    )
    cards = []
    for ed in editions:
        lead = ed.all_items()[0].title if ed.all_items() else ""
        meta = [f"{ed.selected} destaques"]
        if ed.total and ed.total != ed.selected:
            meta.append(f"{ed.total} itens coletados")
        meta.append(f"~{ed.read_min} min")
        lang_badge = f'<span class="card-lang">{html.escape(ed.lang)}</span>' if ed.lang else ""
        cards.append(
            f'<a class="digest-card" href="{html.escape(ed.stem)}.html">'
            f'<div class="card-top"><span class="card-date">{html.escape(ed.date_label)}</span>{lang_badge}</div>'
            + (f'<p class="card-lead">{html.escape(lead)}</p>' if lead else "")
            + f'<p class="card-meta">{html.escape(" · ".join(meta))}</p>'
            + '<span class="card-cta">Ler edição <span aria-hidden="true">→</span></span>'
            "</a>"
        )

    repo_preview = [
        (ed, it) for ed in editions for it in ed.all_items() if is_repo_item(it)
    ][:3]
    repos_teaser = ""
    if repo_preview:
        preview_cards = "".join(render_repo_card_html(ed, it) for ed, it in repo_preview)
        repos_teaser = (
            '<section class="repo-teaser">'
            '<div class="section-head"><h2>Repositórios em alta</h2>'
            '<a class="ghost-btn small" href="repositorios.html">Ver todos →</a></div>'
            f'<div class="results">{preview_cards}</div>'
            "</section>"
        )

    content = (
        '<div class="index-hero">'
        '<p class="eyebrow">Painel</p>'
        f"<h1>{html.escape(SITE_TAGLINE)}</h1>"
        f'<p class="lede">{html.escape(SITE_DESCRIPTION)}</p>'
        f"{stats}"
        "</div>"
        '<section class="explorer" aria-label="Busca">'
        '<div class="search-row">'
        '<input id="search-input" type="search" placeholder="Buscar em todas as notícias, tags, fontes…" '
        'autocomplete="off" aria-label="Buscar notícias">'
        "</div>"
        '<div id="filter-chips" class="chips" role="group" aria-label="Filtrar por seção"></div>'
        '<div id="tag-chips" class="chips tag-chips" role="group" aria-label="Filtrar por tag" hidden></div>'
        '<p id="search-status" class="search-status" hidden></p>'
        '<div id="search-results" class="results" hidden></div>'
        "</section>"
        '<section id="saved-section" class="saved-section" hidden>'
        '<div class="section-head"><h2>Salvos para ler depois</h2>'
        '<button id="clear-saved" class="ghost-btn small" type="button">Limpar</button></div>'
        '<div id="saved-results" class="results"></div>'
        "</section>"
        f"{repos_teaser}"
        '<section class="editions-section" id="editions-section">'
        '<div class="section-head"><h2>Edições</h2></div>'
        f'<div class="digest-list">{"".join(cards)}</div>'
        "</section>"
    )
    page = render_page(
        title=f"{SITE_NAME} — Painel de briefings",
        description=f"Arquivo de briefings diários gerados pelo {SITE_NAME}.",
        content=content,
    )
    (site_dir / "index.html").write_text(page, encoding="utf-8")


def build_search_index(editions: list[Edition], site_dir: Path) -> None:
    items = []
    for ed in editions:
        for sec in ed.sections:
            for it in sec.items:
                items.append(
                    {
                        "id": f"{ed.stem}#{it.anchor}",
                        "stem": ed.stem,
                        "anchor": it.anchor,
                        "date": ed.date.isoformat() if ed.date else "",
                        "date_label": ed.date_label,
                        "profile": sec.name,
                        "title": it.title,
                        "url": it.url,
                        "score": it.score,
                        "score_class": score_class(it.score),
                        "source": it.source,
                        "read_min": it.read_min,
                        "tags": it.tags,
                        "snippet": it.snippet,
                        "text": shorten(it.plain, 900),
                        "is_repo": is_repo_item(it),
                    }
                )
    data = {"items": items}
    payload = "window.HORIZON_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n"
    (site_dir / "search-index.js").write_text(payload, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera site estático a partir dos resumos do Horizon.")
    parser.add_argument("--summaries", type=Path, default=DEFAULT_SUMMARIES)
    parser.add_argument("--out", type=Path, default=DEFAULT_SITE)
    parser.add_argument("--open", action="store_true", help="Abre o site no navegador ao terminar.")
    args = parser.parse_args()

    summaries_dir: Path = args.summaries
    site_dir: Path = args.out

    if not summaries_dir.is_dir():
        print(f"Pasta de resumos nao encontrada: {summaries_dir}")
        return 1
    files = sorted(summaries_dir.glob("horizon-*.md"), key=lambda p: p.stem, reverse=True)
    if not files:
        print(f"Nenhum resumo encontrado em {summaries_dir}")
        return 1

    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "style.css").write_text(SITE_CSS, encoding="utf-8")
    (site_dir / "app.js").write_text(SITE_JS, encoding="utf-8")

    editions = [parse_edition(p) for p in files]
    editions.sort(key=lambda e: (e.date or date.min, e.stem), reverse=True)

    for i, ed in enumerate(editions):
        newer = editions[i - 1] if i > 0 else None
        older = editions[i + 1] if i + 1 < len(editions) else None
        build_digest_page(ed, site_dir, newer, older)

    build_index(editions, site_dir)
    build_repos_page(editions, site_dir)
    build_search_index(editions, site_dir)

    print(f"Site gerado em: {site_dir / 'index.html'}")
    print(f"  {len(editions)} edicao(oes), {sum(e.selected for e in editions)} destaques indexados ({SITE_NAME}).")
    for ed in editions:
        print(f"  - {ed.date_label} ({ed.selected} destaques) -> {ed.stem}.html")

    if args.open:
        webbrowser.open((site_dir / "index.html").resolve().as_uri())
    return 0


PAGE_TEMPLATE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__DESCRIPTION__">
<meta name="theme-color" content="#b8431c">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%23b8431c'/%3E%3Cpath d='M12 42a20 20 0 0 1 40 0' fill='none' stroke='%23fff7ea' stroke-width='5' stroke-linecap='round'/%3E%3Cpath d='M8 48h48' stroke='%23fff7ea' stroke-width='5' stroke-linecap='round'/%3E%3Ccircle cx='32' cy='22' r='5' fill='%23fff7ea'/%3E%3C/svg%3E">
<link rel="stylesheet" href="style.css">
</head>
<body class="__PAGE_CLASS__">
<div class="progress-bar" id="progress-bar" aria-hidden="true"></div>
<header class="site-header">
  <div class="header-inner">
    <div class="header-left">
      <a class="brand" href="index.html">
        <svg class="brand-mark" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 16.5a8 8 0 0 1 16 0" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/><path d="M2.5 19.5h19" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/><circle cx="12" cy="6.4" r="1.7" fill="currentColor"/></svg>__BRAND__<span>.</span>
      </a>
      <nav class="site-nav" aria-label="Seções">__NAV__</nav>
    </div>
    <div class="header-actions">
      <span id="panel-status" class="panel-status" hidden></span>
      <button id="refresh-btn" class="icon-btn refresh-btn" type="button" title="Gerar um novo briefing agora" hidden>&#8635; <span>Atualizar</span></button>
      <button id="font-toggle" class="icon-btn" type="button" title="Alternar tamanho do texto" aria-label="Tamanho do texto">Aa</button>
      <button id="theme-toggle" class="icon-btn" type="button" aria-label="Alternar tema" title="Alternar tema">&#9790;</button>
    </div>
  </div>
</header>
<main class="page">
__CONTENT__
</main>
<button id="to-top" class="to-top" type="button" title="Voltar ao topo" aria-label="Voltar ao topo">↑</button>
<button id="chat-launcher" class="chat-launcher" type="button" aria-label="Abrir chat com a IA" title="Conversar com o Joca">💬 <span>Joca</span></button>
<aside id="chat-panel" class="chat-panel" hidden aria-label="Chat com o Joca">
  <header class="chat-header">
    <div class="chat-title"><strong>Joca</strong><span id="chat-context-label">Assistente do briefing</span></div>
    <div class="chat-header-actions">
      <button id="chat-settings-btn" type="button" title="Configurar chave e modelo" aria-label="Configurações do chat">⚙</button>
      <button id="chat-new-btn" type="button" title="Nova conversa" aria-label="Nova conversa">＋</button>
      <button id="chat-close-btn" type="button" title="Fechar chat" aria-label="Fechar chat">✕</button>
    </div>
  </header>
  <div id="chat-settings" class="chat-settings" hidden>
    <p>Para conversar, informe sua chave gratuita do Gemini. Ela fica salva apenas neste navegador e não vai para o repositório.</p>
    <label id="chat-key-label">API key<input id="chat-key" type="password" autocomplete="off" placeholder="AIza..."></label>
    <label>Modelo<input id="chat-model" type="text" autocomplete="off" value="gemini-3.5-flash-lite"></label>
    <div class="chat-settings-actions">
      <button id="chat-save-settings" type="button">Salvar</button>
      <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">Criar chave grátis ↗</a>
    </div>
  </div>
  <div id="chat-messages" class="chat-messages" aria-live="polite"></div>
  <form id="chat-form" class="chat-form">
    <textarea id="chat-input" rows="1" placeholder="Pergunte sobre esta notícia…" aria-label="Mensagem"></textarea>
    <button id="chat-send" type="submit" aria-label="Enviar mensagem">Enviar</button>
  </form>
</aside>
<footer class="site-footer">__BRAND__ &middot; briefing diário gerado localmente</footer>
<script>window.JOCA_CONFIG = __JOCA_CONFIG__;</script>
<script src="search-index.js"></script>
<script src="app.js"></script>
</body>
</html>
"""

SITE_JS = r"""(function () {
  "use strict";
  var root = document.documentElement;
  var DATA = (window.HORIZON_DATA && window.HORIZON_DATA.items) || [];
  var CFG = window.JOCA_CONFIG || {};
  var chatProxy = String(CFG.chatProxy || "").trim();
  var SAVED_KEY = "horizon-saved";

  function safeGet(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function safeSet(key, val) { try { localStorage.setItem(key, val); } catch (e) {} }

  /* ---------- tema ---------- */
  function isDark() {
    return root.dataset.theme ? root.dataset.theme === "dark"
      : window.matchMedia("(prefers-color-scheme: dark)").matches;
  }
  var themeBtn = document.getElementById("theme-toggle");
  var savedTheme = safeGet("horizon-theme");
  if (savedTheme) root.dataset.theme = savedTheme;
  function syncTheme() {
    if (!themeBtn) return;
    themeBtn.textContent = isDark() ? "\u2600" : "\u263E";
    themeBtn.title = isDark() ? "Tema claro" : "Tema escuro";
  }
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      root.dataset.theme = isDark() ? "light" : "dark";
      safeSet("horizon-theme", root.dataset.theme);
      syncTheme();
    });
  }
  syncTheme();

  /* ---------- tamanho da fonte ---------- */
  var fontBtn = document.getElementById("font-toggle");
  var savedFont = safeGet("horizon-font");
  if (savedFont) root.dataset.font = savedFont;
  if (fontBtn) {
    fontBtn.addEventListener("click", function () {
      root.dataset.font = root.dataset.font === "large" ? "normal" : "large";
      safeSet("horizon-font", root.dataset.font);
    });
  }

  /* ---------- barra de progresso ---------- */
  var bar = document.getElementById("progress-bar");
  if (bar) {
    var onScroll = function () {
      var h = document.documentElement;
      var max = h.scrollHeight - h.clientHeight;
      var pct = max > 0 ? (h.scrollTop / max) * 100 : 0;
      bar.style.width = pct + "%";
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------- salvar para ler depois ---------- */
  function getSaved() {
    try { return JSON.parse(safeGet(SAVED_KEY) || "[]") || []; } catch (e) { return []; }
  }
  function setSaved(list) { safeSet(SAVED_KEY, JSON.stringify(list)); }
  function isSaved(id) { return getSaved().indexOf(id) !== -1; }
  function syncSaveButtons() {
    document.querySelectorAll(".save-btn[data-save]").forEach(function (btn) {
      var on = isSaved(btn.getAttribute("data-save"));
      btn.classList.toggle("is-saved", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.innerHTML = on ? "\u2605 <span>Salvo</span>" : "\u2606 <span>Salvar</span>";
      btn.title = on ? "Remover dos salvos" : "Salvar para ler depois";
    });
  }
  function toggleSaved(id) {
    var list = getSaved();
    var i = list.indexOf(id);
    if (i === -1) list.push(id); else list.splice(i, 1);
    setSaved(list);
    syncSaveButtons();
    renderSaved();
  }
  document.addEventListener("click", function (ev) {
    var btn = ev.target.closest ? ev.target.closest(".save-btn[data-save]") : null;
    if (btn) {
      ev.preventDefault();
      toggleSaved(btn.getAttribute("data-save"));
    }
  });
  syncSaveButtons();

  /* ---------- utilitarios de renderizacao ---------- */
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function norm(s) {
    return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }
  function resultCard(it, withRemove) {
    var href = it.stem + ".html#" + it.anchor;
    var tags = (it.tags || []).map(function (t) { return '<span class="tag">' + esc(t) + "</span>"; }).join("");
    var card =
      '<a class="result-card" href="' + esc(href) + '">' +
      '<div class="result-top">' +
      '<span class="result-date">' + esc(it.date_label) + "</span>" +
      '<span class="result-profile">' + esc(it.profile) + "</span>" +
      '<span class="score ' + esc(it.score_class) + '">' + Number(it.score).toFixed(1) + "</span>" +
      "</div>" +
      "<h3>" + esc(it.title) + "</h3>" +
      "<p>" + esc(it.snippet) + "</p>" +
      '<div class="result-foot"><span class="result-source">' + esc(it.source) + " &middot; " + esc(it.read_min) + " min</span>" +
      (tags ? '<span class="result-tags">' + tags + "</span>" : "") + "</div></a>";
    if (!withRemove) return card;
    return '<div class="result-row">' + card +
      '<button type="button" class="save-btn" data-save="' + esc(it.id) + '" aria-pressed="false">\u2606 <span>Salvar</span></button></div>';
  }

  /* ---------- painel/indice: busca, filtros e salvos ---------- */
  var searchInput = document.getElementById("search-input");
  var chipsBox = document.getElementById("filter-chips");
  var statusEl = document.getElementById("search-status");
  var resultsEl = document.getElementById("search-results");
  var savedSection = document.getElementById("saved-section");
  var savedResults = document.getElementById("saved-results");
  var editionsSection = document.getElementById("editions-section");
  var clearSavedBtn = document.getElementById("clear-saved");

  var activeProfile = "all";
  var activeTag = null;
  var tagChipsBox = document.getElementById("tag-chips");

  function renderSaved() {
    if (!savedSection || !savedResults) return;
    var savedIds = getSaved();
    var items = DATA.filter(function (it) { return savedIds.indexOf(it.id) !== -1; });
    if (!items.length) {
      savedSection.hidden = true;
      savedResults.innerHTML = "";
      return;
    }
    savedSection.hidden = false;
    savedResults.innerHTML = items.map(function (it) { return resultCard(it, true); }).join("");
    syncSaveButtons();
  }

  function applyFilters() {
    if (!searchInput || !resultsEl) return;
    var q = norm(searchInput.value.trim());
    var filtering = q.length > 0 || activeProfile !== "all" || !!activeTag;
    if (!filtering) {
      resultsEl.hidden = true;
      resultsEl.innerHTML = "";
      statusEl.hidden = true;
      if (editionsSection) editionsSection.hidden = false;
      return;
    }
    var tokens = q.split(/\s+/).filter(Boolean);
    var matches = DATA.filter(function (it) {
      if (activeProfile !== "all" && it.profile !== activeProfile) return false;
      if (activeTag && (it.tags || []).indexOf(activeTag) === -1) return false;
      if (!tokens.length) return true;
      var hay = norm([it.title, it.snippet, it.text, (it.tags || []).join(" "), it.profile, it.source, it.date_label].join(" "));
      return tokens.every(function (t) { return hay.indexOf(t) !== -1; });
    });
    if (editionsSection) editionsSection.hidden = true;
    if (savedSection && !getSaved().length) savedSection.hidden = true;
    resultsEl.hidden = false;
    statusEl.hidden = false;
    statusEl.textContent = matches.length === 0
      ? "Nenhuma notícia encontrada para essa busca."
      : matches.length + (matches.length === 1 ? " notícia encontrada" : " notícias encontradas");
    resultsEl.innerHTML = matches.map(function (it) { return resultCard(it, false); }).join("");
  }

  if (chipsBox) {
    var counts = {};
    DATA.forEach(function (it) { counts[it.profile] = (counts[it.profile] || 0) + 1; });
    var profiles = Object.keys(counts);
    var html = '<button type="button" class="chip is-active" data-profile="all">Tudo <span>' + DATA.length + "</span></button>";
    profiles.forEach(function (p) {
      html += '<button type="button" class="chip" data-profile="' + esc(p) + '">' + esc(p) + " <span>" + counts[p] + "</span></button>";
    });
    chipsBox.innerHTML = html;
    chipsBox.addEventListener("click", function (ev) {
      var chip = ev.target.closest ? ev.target.closest(".chip") : null;
      if (!chip) return;
      activeProfile = chip.getAttribute("data-profile");
      chipsBox.querySelectorAll(".chip").forEach(function (c) { c.classList.toggle("is-active", c === chip); });
      applyFilters();
    });
  }
  if (tagChipsBox) {
    var tagCounts = {};
    DATA.forEach(function (it) {
      (it.tags || []).forEach(function (t) { tagCounts[t] = (tagCounts[t] || 0) + 1; });
    });
    var topTags = Object.keys(tagCounts).sort(function (a, b) { return tagCounts[b] - tagCounts[a]; }).slice(0, 12);
    if (topTags.length) {
      tagChipsBox.hidden = false;
      tagChipsBox.innerHTML = topTags.map(function (t) {
        return '<button type="button" class="chip chip-tag" data-tag="' + esc(t) + '">' + esc(t) + "</button>";
      }).join("");
      tagChipsBox.addEventListener("click", function (ev) {
        var chip = ev.target.closest ? ev.target.closest(".chip-tag") : null;
        if (!chip) return;
        var val = chip.getAttribute("data-tag");
        activeTag = activeTag === val ? null : val;
        tagChipsBox.querySelectorAll(".chip-tag").forEach(function (c) {
          c.classList.toggle("is-active", c.getAttribute("data-tag") === activeTag);
        });
        applyFilters();
      });
    }
  }
  if (searchInput) searchInput.addEventListener("input", applyFilters);
  if (clearSavedBtn) {
    clearSavedBtn.addEventListener("click", function () {
      setSaved([]);
      syncSaveButtons();
      renderSaved();
    });
  }
  renderSaved();

  /* ---------- pagina de repositorios ---------- */
  var repoSearch = document.getElementById("repo-search");
  if (repoSearch) {
    var REPO_ITEMS = DATA.filter(function (it) { return it.is_repo; });
    var repoResults = document.getElementById("repo-results");
    var repoTagsBox = document.getElementById("repo-tags");
    var repoStatus = document.getElementById("repo-status");
    var activeRepoTag = null;

    var renderRepos = function () {
      var q = norm(repoSearch.value.trim());
      var tokens = q.split(/\s+/).filter(Boolean);
      var matches = REPO_ITEMS.filter(function (it) {
        if (activeRepoTag && (it.tags || []).indexOf(activeRepoTag) === -1) return false;
        if (!tokens.length) return true;
        var hay = norm([it.title, it.snippet, it.text, (it.tags || []).join(" "), it.source, it.date_label].join(" "));
        return tokens.every(function (t) { return hay.indexOf(t) !== -1; });
      });
      if (repoStatus) {
        repoStatus.hidden = false;
        repoStatus.textContent = matches.length
          ? matches.length + (matches.length === 1 ? " repositório encontrado" : " repositórios encontrados")
          : "";
      }
      if (matches.length) {
        repoResults.innerHTML = matches.map(function (it) { return resultCard(it, true); }).join("");
      } else {
        repoResults.innerHTML = '<p class="empty-state">' + (REPO_ITEMS.length
          ? "Nenhum repositório encontrado para essa busca."
          : "Nenhum repositório coletado ainda. Eles aparecem aqui depois da próxima execução do briefing com o GitHub Trending ativo.") + "</p>";
      }
      syncSaveButtons();
    };

    if (repoTagsBox) {
      var rtc = {};
      REPO_ITEMS.forEach(function (it) {
        (it.tags || []).forEach(function (t) { rtc[t] = (rtc[t] || 0) + 1; });
      });
      var rtop = Object.keys(rtc).sort(function (a, b) { return rtc[b] - rtc[a]; }).slice(0, 12);
      if (rtop.length) {
        repoTagsBox.innerHTML = rtop.map(function (t) {
          return '<button type="button" class="chip chip-rtag" data-tag="' + esc(t) + '">' + esc(t) + " <span>" + rtc[t] + "</span></button>";
        }).join("");
        repoTagsBox.addEventListener("click", function (ev) {
          var chip = ev.target.closest ? ev.target.closest(".chip-rtag") : null;
          if (!chip) return;
          var val = chip.getAttribute("data-tag");
          activeRepoTag = activeRepoTag === val ? null : val;
          repoTagsBox.querySelectorAll(".chip-rtag").forEach(function (c) {
            c.classList.toggle("is-active", c.getAttribute("data-tag") === activeRepoTag);
          });
          renderRepos();
        });
      }
    }
    repoSearch.addEventListener("input", renderRepos);
    if (REPO_ITEMS.length) renderRepos();
  }

  /* ---------- voltar ao topo e atalho / ---------- */
  var toTop = document.getElementById("to-top");
  if (toTop) {
    var onScrollTop = function () {
      toTop.classList.toggle("is-visible", window.scrollY > 500);
    };
    window.addEventListener("scroll", onScrollTop, { passive: true });
    onScrollTop();
    toTop.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "/" || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    var t = ev.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable)) return;
    var box = document.getElementById("search-input") || document.getElementById("repo-search");
    if (box) { ev.preventDefault(); box.focus(); }
  });

  /* ---------- imprimir ---------- */
  var printBtn = document.getElementById("print-btn");
  if (printBtn) printBtn.addEventListener("click", function () { window.print(); });

  /* ---------- atualizar briefing (so no painel local) ---------- */
  var refreshBtn = document.getElementById("refresh-btn");
  var panelStatus = document.getElementById("panel-status");
  var polling = false;

  function setPanelStatus(text, isError) {
    if (!panelStatus) return;
    panelStatus.hidden = !text;
    panelStatus.textContent = text || "";
    panelStatus.classList.toggle("is-error", !!isError);
  }

  function pollStatus() {
    if (polling) return;
    polling = true;
    function tick() {
      fetch("/api/status", { cache: "no-store" })
        .then(function (r) { return r.json(); })
        .then(function (s) {
          if (s.running) {
            refreshBtn.disabled = true;
            setPanelStatus("Atualizando… isso pode levar alguns minutos");
            setTimeout(tick, 3000);
            return;
          }
          refreshBtn.disabled = false;
          if (s.last_result === "success") {
            setPanelStatus("Concluído! Recarregando…");
            location.reload();
          } else if (s.last_result === "failed") {
            setPanelStatus("Falhou — veja data\\logs", true);
            polling = false;
          } else {
            setPanelStatus("");
            polling = false;
          }
        })
        .catch(function () {
          refreshBtn.disabled = false;
          setPanelStatus("Painel não respondeu", true);
          polling = false;
        });
    }
    tick();
  }

  if (refreshBtn && /^https?:$/.test(location.protocol)) {
    refreshBtn.hidden = false;
    refreshBtn.addEventListener("click", function () {
      refreshBtn.disabled = true;
      setPanelStatus("Iniciando atualização…");
      fetch("/api/refresh", { method: "POST" })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, body: j }; }); })
        .then(function (res) {
          if (res.ok) { polling = false; pollStatus(); }
          else {
            refreshBtn.disabled = false;
            if (res.body && res.body.running) { polling = false; pollStatus(); }
            else setPanelStatus((res.body && res.body.error) || "Não foi possível iniciar", true);
          }
        })
        .catch(function () {
          refreshBtn.disabled = false;
          setPanelStatus("Painel não respondeu", true);
        });
    });
    fetch("/api/status", { cache: "no-store" }).then(function (r) { return r.json(); })
      .then(function (s) { if (s.running) pollStatus(); }).catch(function () {});
  }

  /* ---------- chat com IA (Joca) ---------- */
  var chatLauncher = document.getElementById("chat-launcher");
  if (chatLauncher) {
    var chatPanel = document.getElementById("chat-panel");
    var chatClose = document.getElementById("chat-close-btn");
    var chatNew = document.getElementById("chat-new-btn");
    var chatSettingsBtn = document.getElementById("chat-settings-btn");
    var chatSettingsBox = document.getElementById("chat-settings");
    var chatKeyInput = document.getElementById("chat-key");
    var chatModelInput = document.getElementById("chat-model");
    var chatSaveSettings = document.getElementById("chat-save-settings");
    var chatMessages = document.getElementById("chat-messages");
    var chatForm = document.getElementById("chat-form");
    var chatInput = document.getElementById("chat-input");
    var chatSend = document.getElementById("chat-send");
    var chatContextLabel = document.getElementById("chat-context-label");

    var CHAT_KEY = "joca-chat-key", CHAT_MODEL = "joca-chat-model";
    var history = [];
    var contextItem = null;
    var chatBusy = false;

    var chatKey = function () { return (safeGet(CHAT_KEY) || "").trim(); };
    var chatModel = function () { return (safeGet(CHAT_MODEL) || "gemini-3.5-flash-lite").trim(); };

    var renderChatMarkdown = function (text) {
      var safe = esc(text || "");
      safe = safe.replace(/```([\s\S]*?)```/g, function (_, code) { return '<pre class="chat-pre">' + code.trim() + "</pre>"; });
      safe = safe.replace(/`([^`\n]+)`/g, "<code>$1</code>");
      safe = safe.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
      safe = safe.replace(/\n\n+/g, "\n\n");
      safe = safe.replace(/\n/g, "<br>");
      return safe;
    };

    var addBubble = function (role, text) {
      var div = document.createElement("div");
      div.className = "chat-msg " + (role === "user" ? "chat-msg-user" : "chat-msg-model");
      if (role === "user") div.textContent = text;
      else div.innerHTML = renderChatMarkdown(text);
      chatMessages.appendChild(div);
      chatMessages.scrollTop = chatMessages.scrollHeight;
      return div;
    };

    var setContextLabel = function () {
      if (chatContextLabel) {
        chatContextLabel.textContent = contextItem ? ("Sobre: " + contextItem.title) : "Assistente do briefing";
      }
      if (chatInput) {
        chatInput.placeholder = contextItem ? "Pergunte sobre este tópico…" : "Pergunte qualquer coisa…";
      }
    };

    var systemPrompt = function () {
      var parts = [
        "Você é o Joca, assistente do briefing diário de notícias e repositórios. Responda sempre em português do Brasil, de forma clara, direta e útil. Use parágrafos curtos e listas quando ajudar. Baseie-se no contexto fornecido quando existir; diferencie o que está no texto do que é conhecimento geral ou inferência. Se não souber algo ou o texto não bastar, diga o que falta e não invente fatos, números ou citações. Não repita a pergunta; vá direto à resposta."
      ];
      if (contextItem) {
        parts.push(
          "Contexto da notícia/repositório selecionado pelo leitor:\n" +
          "Título: " + contextItem.title + "\n" +
          "Seção: " + contextItem.profile + "\n" +
          "Data do briefing: " + contextItem.date_label + "\n" +
          "Fonte: " + contextItem.source + "\n" +
          "Tags: " + (contextItem.tags || []).join(", ") + "\n" +
          "Link original: " + contextItem.url + "\n" +
          "Resumo: " + contextItem.snippet + "\n" +
          "Texto disponível: " + contextItem.text
        );
      }
      return parts.join("\n\n");
    };

    var resetConversation = function (item) {
      contextItem = item || null;
      history = [];
      chatMessages.innerHTML = "";
      setContextLabel();
      if (contextItem) {
        addBubble("model", "Pergunte o que quiser sobre **" + contextItem.title + "**. Posso explicar o contexto, os impactos práticos, riscos ou o que fazer com isso.");
      } else {
        addBubble("model", "Oi! Sou o **Joca**. Pergunte sobre o briefing de hoje, notícias, repositórios ou qualquer assunto.");
      }
    };

    var setChatBusy = function (v) {
      chatBusy = v;
      if (chatSend) chatSend.disabled = v;
      if (chatInput) chatInput.disabled = v;
    };

    var openChat = function (showSettingsIfNoKey) {
      chatPanel.hidden = false;
      document.body.classList.add("chat-open");
      if (showSettingsIfNoKey && !chatProxy && !chatKey()) {
        chatSettingsBox.hidden = false;
        if (chatKeyInput) chatKeyInput.value = "";
        if (chatKeyInput) chatKeyInput.focus();
      } else if (chatInput) {
        chatInput.focus();
      }
    };
    var closeChat = function () {
      chatPanel.hidden = true;
      document.body.classList.remove("chat-open");
    };

    var callGemini = function () {
      var key = chatKey();
      var model = chatModel();
      var contents = history.map(function (m) {
        return { role: m.role === "assistant" ? "model" : "user", parts: [{ text: m.text }] };
      });
      var body = {
        system_instruction: { parts: [{ text: systemPrompt() }] },
        contents: contents,
        generationConfig: { temperature: 0.4, maxOutputTokens: 1024 }
      };
      var url;
      if (chatProxy) {
        url = chatProxy.replace(/\/+$/, "") + "?model=" + encodeURIComponent(model);
      } else {
        url = "https://generativelanguage.googleapis.com/v1beta/models/" +
          encodeURIComponent(model) + ":generateContent?key=" + encodeURIComponent(key);
      }
      return fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (data) {
          if (!r.ok) {
            var msg = (data && data.error && data.error.message) || ("HTTP " + r.status);
            throw new Error(msg);
          }
          var cand = data.candidates && data.candidates[0];
          var parts = (cand && cand.content && cand.content.parts) || [];
          var text = parts.map(function (p) { return p.text || ""; }).join("").trim();
          if (!text) throw new Error("A IA não retornou texto (pode ter bloqueado por segurança ou cota).");
          return text;
        });
      });
    };

    chatLauncher.addEventListener("click", function () {
      if (!chatMessages.children.length) resetConversation(null);
      openChat(true);
    });
    if (chatClose) chatClose.addEventListener("click", closeChat);
    if (chatNew) {
      chatNew.addEventListener("click", function () {
        resetConversation(null);
        if (chatInput) chatInput.focus();
      });
    }
    if (chatSettingsBtn) {
      chatSettingsBtn.addEventListener("click", function () {
        chatSettingsBox.hidden = !chatSettingsBox.hidden;
        if (!chatSettingsBox.hidden && chatKeyInput) {
          chatKeyInput.value = "";
          chatKeyInput.placeholder = chatKey() ? "Chave salva (deixe em branco para manter)" : "AIza...";
          if (chatModelInput) chatModelInput.value = chatModel();
          chatKeyInput.focus();
        }
      });
    }
    if (chatSaveSettings) {
      chatSaveSettings.addEventListener("click", function () {
        var k = (chatKeyInput && chatKeyInput.value ? chatKeyInput.value : "").trim();
        var m = (chatModelInput && chatModelInput.value ? chatModelInput.value : "").trim() || "gemini-3.5-flash-lite";
        if (k) safeSet(CHAT_KEY, k);
        safeSet(CHAT_MODEL, m);
        chatSettingsBox.hidden = true;
        if (chatProxy || chatKey()) {
          addBubble("model", "Configurações salvas. Pode perguntar!");
          if (chatInput) chatInput.focus();
        }
      });
    }
    chatForm.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (chatBusy) return;
      var text = (chatInput.value || "").trim();
      if (!text) return;
      if (!chatProxy && !chatKey()) {
        addBubble("model", "Para conversar, configure sua chave do Gemini em ⚙ Configurações. Ela fica salva só neste navegador.");
        chatSettingsBox.hidden = false;
        if (chatKeyInput) chatKeyInput.focus();
        return;
      }
      chatInput.value = "";
      addBubble("user", text);
      history.push({ role: "user", text: text });
      var typing = addBubble("model", "Pensando…");
      typing.classList.add("chat-typing");
      setChatBusy(true);
      callGemini().then(function (answer) {
        if (typing.parentNode) typing.parentNode.removeChild(typing);
        addBubble("model", answer);
        history.push({ role: "assistant", text: answer });
        setChatBusy(false);
        chatInput.focus();
      }).catch(function (err) {
        if (typing.parentNode) typing.parentNode.removeChild(typing);
        addBubble("model", "Não consegui responder: " + (err && err.message ? err.message : "erro desconhecido") + ".");
        setChatBusy(false);
      });
    });
    if (chatInput) {
      chatInput.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
          ev.preventDefault();
          if (chatForm.requestSubmit) chatForm.requestSubmit();
          else chatSend.click();
        }
      });
    }
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && chatPanel && !chatPanel.hidden) closeChat();
    });
    document.addEventListener("click", function (ev) {
      var askBtn = ev.target.closest ? ev.target.closest(".ask-btn[data-ask]") : null;
      if (!askBtn) return;
      ev.preventDefault();
      var id = askBtn.getAttribute("data-ask");
      var item = null;
      for (var i = 0; i < DATA.length; i++) { if (DATA[i].id === id) { item = DATA[i]; break; } }
      if (!item) {
        var art = askBtn.closest(".item");
        var h = art ? art.querySelector("h3") : null;
        item = {
          title: h ? h.textContent.trim() : "este tópico",
          profile: "", date_label: "", source: "", tags: [], url: "",
          snippet: "", text: art ? art.textContent.slice(0, 1500) : ""
        };
      }
      resetConversation(item);
      openChat(!chatProxy && !chatKey());
      if (!chatProxy && !chatKey()) {
        addBubble("model", "Para eu responder, falta configurar sua chave do Gemini em ⚙ Configurações (fica só neste navegador).");
      }
    });
    if (chatModelInput) chatModelInput.value = chatModel();
    if (chatProxy) {
      var keyLabel = document.getElementById("chat-key-label");
      if (keyLabel) keyLabel.hidden = true;
      var settingsText = chatSettingsBox ? chatSettingsBox.querySelector("p") : null;
      if (settingsText) settingsText.textContent = "O chat já está conectado ao proxy do Joca — não precisa cadastrar chave. Você pode trocar o modelo abaixo.";
    }
    setContextLabel();
  }
})();
"""

SITE_CSS = r""":root {
  color-scheme: light;
  --bg: #f6f2e9;
  --bg-soft: #eee8dc;
  --surface: #fffdf8;
  --ink: #1e1a15;
  --ink-soft: #4b443b;
  --muted: #7c7467;
  --line: #e4dccd;
  --accent: #b8431c;
  --accent-soft: #fbe5d7;
  --green: #1c6b46;
  --green-soft: #dff1e5;
  --shadow: 0 1px 2px rgba(70, 52, 24, .05), 0 10px 28px -16px rgba(70, 52, 24, .25);
  --serif: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif;
  --sans: "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif;
  --radius: 16px;
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #131210;
  --bg-soft: #201d19;
  --surface: #1b1916;
  --ink: #f3ede2;
  --ink-soft: #cfc5b5;
  --muted: #9a9082;
  --line: #2e2a24;
  --accent: #f0894d;
  --accent-soft: #33231a;
  --green: #7fd0a2;
  --green-soft: #173326;
  --shadow: 0 1px 2px rgba(0, 0, 0, .35), 0 12px 30px -16px rgba(0, 0, 0, .7);
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --bg: #131210;
    --bg-soft: #201d19;
    --surface: #1b1916;
    --ink: #f3ede2;
    --ink-soft: #cfc5b5;
    --muted: #9a9082;
    --line: #2e2a24;
    --accent: #f0894d;
    --accent-soft: #33231a;
    --green: #7fd0a2;
    --green-soft: #173326;
    --shadow: 0 1px 2px rgba(0, 0, 0, .35), 0 12px 30px -16px rgba(0, 0, 0, .7);
  }
}
:root[data-font="large"] { --base-size: 19px; }

* { box-sizing: border-box; }
[hidden] { display: none !important; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  font-size: var(--base-size, 17px);
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }

.progress-bar {
  position: fixed; top: 0; left: 0; z-index: 40;
  height: 3px; width: 0; background: var(--accent);
  transition: width .1s linear;
}
.index-page .progress-bar { display: none; }

.site-header {
  position: sticky; top: 0; z-index: 20;
  border-bottom: 1px solid var(--line);
  background: var(--bg);
}
@supports (backdrop-filter: blur(8px)) {
  .site-header { background: color-mix(in srgb, var(--bg) 86%, transparent); backdrop-filter: blur(12px); }
}
.header-inner {
  max-width: 1000px; margin: 0 auto; padding: 12px 24px;
  display: flex; align-items: center; justify-content: space-between; gap: 14px;
}
.brand {
  font-size: .82rem; font-weight: 700; letter-spacing: .22em;
  text-transform: uppercase; color: var(--ink); white-space: nowrap;
}
.brand span { color: var(--accent); }
.brand:hover { text-decoration: none; }
.header-actions { display: flex; align-items: center; gap: 8px; }
.icon-btn {
  height: 36px; min-width: 36px; padding: 0 9px;
  border-radius: 999px; border: 1px solid var(--line);
  background: var(--surface); color: var(--ink);
  font-family: var(--sans); font-size: 14px; line-height: 1; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center; gap: 5px;
}
.icon-btn:hover { border-color: var(--accent); color: var(--accent); }
.icon-btn:disabled { opacity: .55; cursor: default; }
.refresh-btn { font-weight: 600; padding: 0 13px; }
.refresh-btn span { font-size: .8rem; }
.panel-status {
  font-size: .78rem; color: var(--muted); white-space: nowrap;
  max-width: 320px; overflow: hidden; text-overflow: ellipsis;
}
.panel-status.is-error { color: var(--accent); }

.page { max-width: 840px; margin: 0 auto; padding: 0 24px 72px; }

.digest-hero, .index-hero { padding: 44px 0 8px; }
.back {
  display: inline-block; font-size: .82rem; letter-spacing: .04em;
  color: var(--muted); margin-bottom: 22px;
}
.back:hover { color: var(--accent); text-decoration: none; }
.eyebrow {
  margin: 0 0 8px; font-size: .74rem; font-weight: 700;
  letter-spacing: .18em; text-transform: uppercase; color: var(--accent);
}
h1 {
  font-family: var(--serif); font-weight: 600;
  font-size: clamp(2.1rem, 5.2vw, 3.1rem);
  line-height: 1.08; letter-spacing: -.01em; margin: 0 0 16px;
}
.lede {
  margin: 0 0 8px; padding-left: 14px; border-left: 3px solid var(--accent);
  color: var(--ink-soft); font-size: 1.02rem;
}
.hero-meta {
  display: flex; align-items: center; justify-content: space-between;
  flex-wrap: wrap; gap: 10px; margin-top: 18px;
  color: var(--muted); font-size: .84rem;
}
.ghost-btn {
  border: 1px solid var(--line); background: var(--surface); color: var(--ink-soft);
  border-radius: 999px; padding: 7px 14px; font: inherit; font-size: .8rem;
  font-weight: 600; cursor: pointer;
}
.ghost-btn:hover { border-color: var(--accent); color: var(--accent); }
.ghost-btn.small { padding: 5px 11px; font-size: .76rem; }

.stats { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 26px; }
.stat {
  background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
  padding: 12px 18px; min-width: 104px; box-shadow: var(--shadow);
}
.stat strong { display: block; font-family: var(--serif); font-size: 1.6rem; line-height: 1.1; }
.stat span { font-size: .74rem; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }

/* ---------- explorador (busca/filtros) ---------- */
.explorer { margin: 30px 0 8px; }
.search-row { position: relative; }
#search-input {
  width: 100%; padding: 14px 18px; font: inherit; font-size: 1rem;
  color: var(--ink); background: var(--surface);
  border: 1px solid var(--line); border-radius: 14px; box-shadow: var(--shadow);
  outline: none;
}
#search-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
#search-input::placeholder { color: var(--muted); }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip {
  border: 1px solid var(--line); background: var(--surface); color: var(--ink-soft);
  border-radius: 999px; padding: 6px 13px; font: inherit; font-size: .8rem;
  cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
}
.chip span { font-size: .7rem; color: var(--muted); }
.chip:hover { border-color: var(--accent); }
.chip.is-active { background: var(--accent); border-color: var(--accent); color: #fff8f0; }
.chip.is-active span { color: rgba(255, 248, 240, .8); }
.search-status { margin: 16px 0 8px; font-size: .84rem; color: var(--muted); }
.results { display: grid; gap: 12px; margin-top: 10px; }
.result-row { position: relative; }
.result-card {
  display: block; background: var(--surface); border: 1px solid var(--line);
  border-radius: 14px; padding: 18px 20px; color: var(--ink); box-shadow: var(--shadow);
  transition: transform .15s ease, border-color .15s ease;
}
.result-card:hover { text-decoration: none; transform: translateY(-1px); border-color: var(--accent); }
.result-top { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 6px; }
.result-date { font-size: .76rem; font-weight: 700; letter-spacing: .06em; color: var(--muted); text-transform: uppercase; }
.result-profile { font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
.result-card h3 { font-family: var(--serif); font-weight: 600; font-size: 1.18rem; line-height: 1.3; margin: 0 0 6px; }
.result-card p { margin: 0 0 10px; color: var(--ink-soft); font-size: .92rem; }
.result-foot { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.result-source { font-size: .74rem; color: var(--muted); }
.result-tags { display: inline-flex; flex-wrap: wrap; gap: 5px; }
.result-row > .save-btn { position: absolute; top: 14px; right: 14px; }

/* ---------- salvos e secoes ---------- */
.saved-section { margin: 26px 0 10px; }
.section-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 30px 0 14px; }
.section-head h2 {
  font-family: var(--serif); font-weight: 600; font-size: 1.5rem; line-height: 1.2; margin: 0;
}
.saved-section .section-head h2 { color: var(--accent); }

.toc {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  box-shadow: var(--shadow); padding: 22px 26px 16px; margin: 30px 0 40px;
}
.toc-title { margin: 0 0 10px; font-size: .72rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); }
.toc-cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 8px 30px; }
.toc-group { margin: 12px 0 4px; font-size: .76rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.toc ol { margin: 0; padding-left: 1.35em; }
.toc li { margin: 5px 0; color: var(--ink-soft); }
.toc li a { color: var(--ink); }
.toc li a:hover { color: var(--accent); text-decoration: none; }

.digest-body > h2 {
  font-family: var(--serif); font-weight: 600; font-size: 1.75rem; line-height: 1.2;
  margin: 46px 0 18px; padding-bottom: 10px; border-bottom: 1px solid var(--line);
}
.digest-body > h2:first-of-type { margin-top: 10px; }
.item hr { display: none; }

.item {
  position: relative; background: var(--surface); border: 1px solid var(--line);
  border-radius: var(--radius); box-shadow: var(--shadow); padding: 22px 28px 20px;
  margin: 0 0 20px; scroll-margin-top: 84px;
}
.item-meta-row { display: flex; align-items: center; flex-wrap: wrap; gap: 9px; margin-bottom: 10px; }
.item h3 { font-family: var(--serif); font-weight: 600; font-size: 1.38rem; line-height: 1.25; margin: 0 0 12px; }
.item h3 a { color: var(--ink); }
.item h3 a:hover { color: var(--accent); text-decoration: none; }
.item-body p { margin: 0 0 12px; color: var(--ink-soft); }
.item-body p:first-of-type { color: var(--ink); font-size: 1.01rem; }
.item-body strong { color: var(--ink); font-weight: 600; }
.item-body a { border-bottom: 1px solid transparent; }
.item-body a:hover { border-color: currentColor; text-decoration: none; }

.item-source {
  font-size: .72rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--muted);
}
.item-read { font-size: .74rem; color: var(--muted); }

.score {
  display: inline-block; vertical-align: middle; padding: 2px 9px;
  border-radius: 999px; font-family: var(--sans); font-size: .76rem; font-weight: 700;
  line-height: 1.5; letter-spacing: 0; white-space: nowrap;
}
.score::after { content: "/10"; opacity: .55; font-weight: 500; }
.score-high { background: var(--green-soft); color: var(--green); }
.score-mid { background: var(--accent-soft); color: var(--accent); }
.score-low { background: var(--bg-soft); color: var(--muted); }

.save-btn {
  margin-left: auto; border: 1px solid var(--line); background: transparent; color: var(--muted);
  border-radius: 999px; padding: 4px 11px; font: inherit; font-size: .74rem; font-weight: 600;
  cursor: pointer; display: inline-flex; align-items: center; gap: 4px;
}
.save-btn:hover { border-color: var(--accent); color: var(--accent); }
.save-btn.is-saved { background: var(--accent-soft); border-color: transparent; color: var(--accent); }

.tags { display: flex; flex-wrap: wrap; align-items: center; gap: 7px; margin: 14px 0 0 !important; }
.tags-label { font-size: .68rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--muted); margin-right: 2px; }
.tag {
  display: inline-block; padding: 3px 10px; border: 1px solid var(--line);
  border-radius: 999px; background: var(--bg-soft); color: var(--ink-soft);
  font-size: .78rem; line-height: 1.5;
}

details {
  margin: 8px 0 14px; padding: 7px 12px; border: 1px solid var(--line);
  border-radius: 10px; background: var(--bg-soft); font-size: .92rem;
}
details summary { cursor: pointer; color: var(--muted); font-weight: 600; font-size: .84rem; }
details ul { margin: 8px 0 4px; padding-left: 1.25em; }
details li { margin: 3px 0; }
details a { color: var(--accent); }

.digest-list { display: grid; gap: 16px; }
.digest-card {
  display: block; background: var(--surface); border: 1px solid var(--line);
  border-radius: var(--radius); box-shadow: var(--shadow); padding: 22px 26px;
  color: var(--ink); transition: transform .16s ease, border-color .16s ease;
}
.digest-card:hover { text-decoration: none; transform: translateY(-2px); border-color: var(--accent); }
.card-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.card-date { font-family: var(--serif); font-size: 1.5rem; font-weight: 600; }
.card-lang {
  font-size: .68rem; font-weight: 700; letter-spacing: .12em; color: var(--muted);
  border: 1px solid var(--line); border-radius: 6px; padding: 2px 7px;
}
.card-lead { margin: 8px 0 4px; color: var(--ink-soft); }
.card-meta { margin: 4px 0 0; font-size: .84rem; color: var(--muted); }
.card-cta { display: inline-block; margin-top: 12px; font-size: .86rem; font-weight: 600; color: var(--accent); }

.edition-nav { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 34px; }
.nav-card {
  display: flex; flex-direction: column; gap: 3px; padding: 16px 18px;
  border: 1px solid var(--line); border-radius: 14px; background: var(--surface);
  color: var(--ink); box-shadow: var(--shadow);
}
.nav-card:hover { text-decoration: none; border-color: var(--accent); }
.nav-next { text-align: right; }
.nav-label { font-size: .72rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--accent); }
.nav-title { font-family: var(--serif); font-size: 1.05rem; }
.nav-empty { visibility: hidden; }

.site-footer {
  border-top: 1px solid var(--line); padding: 22px 24px 30px;
  text-align: center; font-size: .8rem; color: var(--muted);
}

@media (max-width: 680px) {
  body { font-size: var(--base-size, 16px); }
  .page { padding: 0 16px 56px; }
  .header-inner { padding: 11px 14px; }
  .panel-status { display: none; }
  .refresh-btn span { display: none; }
  .digest-hero, .index-hero { padding-top: 30px; }
  .item { padding: 20px 18px 16px; }
  .item h3 { font-size: 1.22rem; }
  .toc { padding: 18px 18px 12px; }
  .digest-body > h2 { font-size: 1.45rem; }
  .edition-nav { grid-template-columns: 1fr; }
  .nav-empty { display: none; }
  .result-row > .save-btn { position: static; margin: 8px 0 0; }
}

@media print {
  .site-header, .site-footer, .back, .toc, .hero-meta .ghost-btn, .save-btn,
  .edition-nav, .progress-bar { display: none !important; }
  body { background: #fff; color: #000; font-size: 11pt; }
  .item { box-shadow: none; border-color: #ccc; break-inside: avoid; }
  .page { max-width: none; padding: 0; }
  a { color: #000; }
}

/* ---------- v3: marca, navegacao, repositorios e polimento ---------- */
body { background: radial-gradient(900px 420px at 86% -10%, var(--accent-soft), transparent 62%) fixed, var(--bg); }
.header-left { display: flex; align-items: center; gap: 18px; min-width: 0; }
.brand { display: inline-flex; align-items: center; gap: 7px; }
.brand-mark { width: 17px; height: 17px; color: var(--accent); flex: none; }
.site-nav { display: flex; align-items: center; gap: 4px; }
.site-nav a {
  font-size: .8rem; font-weight: 600; color: var(--muted);
  padding: 6px 11px; border-radius: 999px; white-space: nowrap;
}
.site-nav a:hover { color: var(--ink); text-decoration: none; background: var(--bg-soft); }
.site-nav a.is-active { color: var(--accent); background: var(--accent-soft); }
.tag-chips { margin-top: 9px; }
.chip-tag, .chip-rtag { font-size: .76rem; padding: 4px 10px; }
.repo-section { margin: 36px 0 8px; }
.repo-teaser { margin: 38px 0 4px; }
.section-note { margin: -6px 0 14px; color: var(--muted); font-size: .88rem; }
.repo-teaser .section-head a.ghost-btn {
  border: 1px solid var(--line); border-radius: 999px; padding: 7px 14px;
  font-size: .8rem; font-weight: 600; color: var(--ink-soft); background: var(--surface);
}
.repo-teaser .section-head a.ghost-btn:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
.empty-state {
  border: 1px dashed var(--line); border-radius: 14px; padding: 26px 22px;
  color: var(--muted); text-align: center;
  background: color-mix(in srgb, var(--surface) 60%, transparent);
}
.curated-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.curated-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 14px;
  padding: 18px 20px; box-shadow: var(--shadow); display: flex; flex-direction: column;
}
.curated-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px; }
.curated-cat {
  font-size: .68rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
  color: var(--accent); background: var(--accent-soft); border-radius: 999px; padding: 3px 9px;
}
.curated-link { font-size: .74rem; color: var(--muted); }
.curated-link:hover { color: var(--accent); text-decoration: none; }
.curated-card h3 { font-family: var(--serif); font-size: 1.22rem; font-weight: 600; margin: 0 0 6px; line-height: 1.25; }
.curated-card h3 a { color: var(--ink); }
.curated-card h3 a:hover { color: var(--accent); text-decoration: none; }
.curated-card p { margin: 0 0 8px; color: var(--ink-soft); font-size: .92rem; }
.curated-why {
  margin-top: auto !important; color: var(--muted) !important;
  font-size: .84rem !important; border-top: 1px solid var(--line); padding-top: 9px;
}
.to-top {
  position: fixed; right: 20px; bottom: 22px; z-index: 30; width: 42px; height: 42px;
  border-radius: 999px; border: 1px solid var(--line); background: var(--surface);
  color: var(--ink); font-size: 18px; cursor: pointer; box-shadow: var(--shadow);
  opacity: 0; pointer-events: none; transform: translateY(6px);
  transition: opacity .18s ease, transform .18s ease, border-color .15s ease;
}
.to-top.is-visible { opacity: 1; pointer-events: auto; transform: translateY(0); }
.to-top:hover { border-color: var(--accent); color: var(--accent); }
@media (max-width: 680px) {
  .header-inner { flex-wrap: wrap; row-gap: 8px; }
  .site-nav a { padding: 5px 8px; font-size: .76rem; }
  .curated-grid { grid-template-columns: 1fr; }
  .to-top { right: 14px; bottom: 16px; }
}
@media (max-width: 430px) {
  .brand { font-size: .72rem; letter-spacing: .14em; }
  .header-left { gap: 8px; }
}

/* ---------- chat com IA ---------- */
.ask-btn {
  margin-left: auto; border: 1px solid var(--accent); background: var(--accent-soft);
  color: var(--accent); border-radius: 999px; padding: 4px 11px; font: inherit;
  font-size: .74rem; font-weight: 700; cursor: pointer;
  display: inline-flex; align-items: center; gap: 4px;
}
.ask-btn:hover { background: var(--accent); color: #fff8f0; }
.item-meta-row .save-btn { margin-left: 0; }
.chat-launcher {
  position: fixed; right: 20px; bottom: 20px; z-index: 60; border: 0; border-radius: 999px;
  padding: 12px 18px; background: var(--accent); color: #fff8f0; font: inherit;
  font-size: .86rem; font-weight: 700; cursor: pointer;
  box-shadow: 0 10px 26px -10px rgba(184, 67, 28, .65);
  display: inline-flex; align-items: center; gap: 7px;
}
.chat-launcher:hover { filter: brightness(1.06); }
.to-top { bottom: 78px; }
.chat-panel {
  position: fixed; right: 20px; bottom: 78px; z-index: 55;
  width: min(400px, calc(100vw - 28px)); height: min(620px, calc(100vh - 110px));
  display: flex; flex-direction: column; background: var(--surface);
  border: 1px solid var(--line); border-radius: 18px;
  box-shadow: 0 24px 60px -20px rgba(30, 20, 10, .45); overflow: hidden;
}
.chat-header {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 12px 14px; border-bottom: 1px solid var(--line); background: var(--bg-soft);
}
.chat-title { display: flex; flex-direction: column; min-width: 0; }
.chat-title strong { font-family: var(--serif); font-size: 1.1rem; line-height: 1.1; }
.chat-title span {
  font-size: .7rem; color: var(--muted); white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; max-width: 230px;
}
.chat-header-actions { display: flex; gap: 4px; }
.chat-header-actions button {
  width: 30px; height: 30px; border-radius: 999px; border: 1px solid var(--line);
  background: var(--surface); color: var(--ink-soft); cursor: pointer; font-size: 14px; line-height: 1;
}
.chat-header-actions button:hover { border-color: var(--accent); color: var(--accent); }
.chat-settings {
  padding: 12px 14px; border-bottom: 1px solid var(--line); background: var(--surface);
  font-size: .8rem; display: flex; flex-direction: column; gap: 8px;
}
.chat-settings p { margin: 0; color: var(--muted); font-size: .78rem; line-height: 1.45; }
.chat-settings label {
  display: flex; flex-direction: column; gap: 3px; font-weight: 600;
  color: var(--ink-soft); font-size: .74rem;
}
.chat-settings input {
  padding: 7px 9px; border: 1px solid var(--line); border-radius: 8px;
  background: var(--bg); color: var(--ink); font: inherit; font-size: .82rem;
}
.chat-settings-actions { display: flex; align-items: center; gap: 12px; }
.chat-settings-actions button {
  border: 0; border-radius: 999px; padding: 7px 14px; background: var(--accent);
  color: #fff8f0; font: inherit; font-size: .8rem; font-weight: 700; cursor: pointer;
}
.chat-settings-actions a { font-size: .78rem; }
.chat-messages {
  flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column;
  gap: 10px; background: var(--bg);
}
.chat-msg {
  max-width: 88%; padding: 9px 12px; border-radius: 14px; font-size: .88rem;
  line-height: 1.5; white-space: normal; overflow-wrap: anywhere;
}
.chat-msg-user {
  align-self: flex-end; background: var(--accent); color: #fff8f0; border-bottom-right-radius: 4px;
}
.chat-msg-model {
  align-self: flex-start; background: var(--surface); border: 1px solid var(--line);
  color: var(--ink); border-bottom-left-radius: 4px;
}
.chat-msg-model strong { color: var(--ink); }
.chat-msg-model code { background: var(--bg-soft); padding: 1px 5px; border-radius: 5px; font-size: .82rem; }
.chat-pre { background: var(--bg-soft); padding: 8px 10px; border-radius: 8px; overflow-x: auto; white-space: pre-wrap; margin: 6px 0; }
.chat-typing { color: var(--muted); font-style: italic; }
.chat-form { display: flex; gap: 8px; padding: 10px 12px; border-top: 1px solid var(--line); background: var(--surface); }
.chat-form textarea {
  flex: 1; resize: none; min-height: 38px; max-height: 110px; padding: 9px 11px;
  border: 1px solid var(--line); border-radius: 12px; background: var(--bg);
  color: var(--ink); font: inherit; font-size: .88rem; line-height: 1.4; outline: none;
}
.chat-form textarea:focus { border-color: var(--accent); }
.chat-form button {
  border: 0; border-radius: 12px; padding: 0 14px; background: var(--accent);
  color: #fff8f0; font: inherit; font-size: .82rem; font-weight: 700; cursor: pointer;
}
.chat-form button:disabled { opacity: .55; cursor: default; }
@media (max-width: 680px) {
  .ask-btn span { display: none; }
  .chat-launcher { right: 14px; bottom: 14px; padding: 11px 15px; }
  .to-top { right: 14px; bottom: 68px; }
  .chat-panel { right: 8px; left: 8px; bottom: 70px; width: auto; height: min(72vh, 620px); }
}
@media print {
  .chat-launcher, .chat-panel, .ask-btn { display: none !important; }
}
"""


if __name__ == "__main__":
    raise SystemExit(main())
