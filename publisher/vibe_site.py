"""Render an article into a checkout of psalovsky/vibe_science (GitHub Pages, /docs)."""
import html
import json
import re
import shutil
from urllib.parse import quote
from pathlib import Path

import markdown

BASE = "https://psalovsky.github.io/vibe_science/"
FAV = "https://findaivalue.com/insights/"
SECTION = "articles"


def article_url(slug):
    return f"{BASE}{SECTION}/{slug}/"


def page(title, description, canonical, depth, content, image_url=None):
    up = "../" * depth
    esc = html.escape
    og_image = image_url or BASE + "assets/vibe-science-icon.png"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Vibe Science</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Vibe Science">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="{'summary_large_image' if image_url else 'summary'}">
<link rel="stylesheet" href="{up}style.css"><link rel="icon" type="image/png" href="{up}assets/vibe-science-icon.png">
</head><body>
<header class="wrap nav"><a class="brand" href="{up}"><img class="brand-icon" src="{up}assets/vibe-science-icon.png" alt="" width="44" height="44"><span class="brand-wordmark">VIBE<span>SCIENCE</span></span></a><nav aria-label="Main navigation"><a href="{up}#research">Research</a><a href="{up}{SECTION}/">Articles</a><a href="{up}#about">Manifesto</a><a href="{up}#join">Join</a><a href="https://github.com/psalovsky/vibe_science">GitHub ↗</a></nav></header>
<main class="wrap section research-detail">
{content}
</main>
<footer class="wrap footer"><span>Vibe Science — open research</span><a href="{up}{SECTION}/">All articles</a></footer>
</body></html>
"""


def render_article(article, docs):
    """Write docs/articles/<slug>/ and return the public URL."""
    meta = article.meta
    out = Path(docs) / SECTION / article.slug
    out.mkdir(parents=True, exist_ok=True)
    body = article.body.split("\n", 1)
    title = meta["title"]
    rest = body[1] if len(body) > 1 else ""
    text_html = markdown.markdown(rest, extensions=["extra", "sane_lists"], output_format="html")
    image_url = None
    figure = ""
    image = article.image_path()
    if image is not None:
        shutil.copy2(image, out / image.name)
        image_url = article_url(article.slug) + quote(image.name)
        alt = html.escape(meta.get("image_alt", title))
        figure = f'<p><img src="{quote(image.name)}" alt="{alt}" style="width:100%;height:auto;border-radius:9px;border:1px solid var(--line)"></p>'
    for extra in article.folder.iterdir():  # other images referenced from the text
        if extra.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp") and extra != image:
            shutil.copy2(extra, out / extra.name)
    eyebrow = html.escape(meta.get("topic", "Article")) + " / " + html.escape(meta["date"])
    status = f'<p class="science-status">{html.escape(meta["evidence"])}</p>' if meta.get("evidence") else ""
    content = (f'<p class="eyebrow">{eyebrow}</p><h1>{html.escape(title)}</h1>{status}'
               f'<p class="lead">{html.escape(meta["summary"])}</p>{figure}\n{text_html}\n'
               f'<div class="actions"><a class="button outline" href="../">All articles</a></div>')
    url = article_url(article.slug)
    canonical = article.public_url()  # may point to FindAIValue when that is the home copy
    (out / "index.html").write_text(page(title, meta["summary"], canonical, 2, content, image_url), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({
        "slug": article.slug, "title": title, "date": meta["date"], "summary": meta["summary"],
        "topic": meta.get("topic", "Article"), "image": image.name if image is not None else None,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    render_index(docs)
    if canonical == url:  # a copy whose home is elsewhere stays out of the sitemap
        add_to_sitemap(docs, url)
    add_to_sitemap(docs, BASE + SECTION + "/")
    return url, image_url


def render_index(docs):
    root = Path(docs) / SECTION
    items = []
    for meta_file in root.glob("*/meta.json"):
        items.append(json.loads(meta_file.read_text(encoding="utf-8")))
    items.sort(key=lambda m: (m["date"], m["slug"]), reverse=True)
    cards = []
    for m in items:
        e = html.escape
        cards.append(
            f'<article class="research-card"><div class="card-copy"><p class="tag">{e(m["topic"])} · {e(m["date"])}</p>'
            f'<h3><a href="{e(m["slug"])}/">{e(m["title"])}</a></h3><p>{e(m["summary"])}</p>'
            f'<div class="card-bottom"><span class="science-status">Article</span>'
            f'<a class="arrow" href="{e(m["slug"])}/" aria-label="Read {e(m["title"])}">→</a></div></div></article>')
    content = ('<p class="eyebrow">Vibe Science</p><h1>Articles</h1>'
               '<p class="lead">Essays, research notes and experiment write-ups from the Vibe Science community.</p>'
               f'<div class="research-grid" style="margin-top:28px">{"".join(cards) or "<p>No articles yet.</p>"}</div>')
    html_text = page("Articles", "Essays, research notes and experiment write-ups from Vibe Science.",
                     BASE + SECTION + "/", 1, content)
    # The index is wider than a single article.
    html_text = html_text.replace('class="wrap section research-detail"', 'class="wrap section"')
    (root / "index.html").write_text(html_text, encoding="utf-8")


def add_to_sitemap(docs, url):
    path = Path(docs) / "sitemap.xml"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if f"<loc>{url}</loc>" in text:
        return
    text = re.sub(r"</urlset>\s*$", f"<url><loc>{url}</loc></url>\n</urlset>\n", text)
    path.write_text(text, encoding="utf-8")
