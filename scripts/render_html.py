"""
Рендер JSON постов → лендинг HTML в стиле Nothing-design.

Читает topics/*.md (если есть) для executive summary и маппинга поста → темы.
Каждая карточка ссылается на Obsidian-vault через obsidian:// deep-link.
Vault должен называться `digest`.

Usage:
    python scripts/render_html.py <json_path> [--out digest/landing.html] [--vault digest]
"""
import argparse
import html
import json
import re
import urllib.parse
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TOPICS_DIR = PROJECT_ROOT / 'digest' / 'topics'

TOPIC_ORDER = ['models', 'methods', 'dev_tools', 'products', 'ecosystem', 'meta']
TOPIC_TITLES = {
    'models':    'Модели',
    'methods':   'Методы',
    'dev_tools': 'Инструменты',
    'products':  'Продукты',
    'ecosystem': 'Индустрия',
    'meta':      'Оффтоп',
}


# ── helpers ──────────────────────────────────────────────────────────────────

def slug(s: str) -> str:
    s = str(s).lstrip('@')
    return re.sub(r'[^A-Za-z0-9_\-]', '_', s)


def post_url(msg):
    author = str(msg['author']).lstrip('@')
    if author.lstrip('-').isdigit():
        author_clean = author.lstrip('-').removeprefix('100')
        return f"https://t.me/c/{author_clean}/{msg['id']}"
    return f"https://t.me/{author}/{msg['id']}"


def obsidian_url(vault: str, path: str) -> str:
    return f"obsidian://open?vault={urllib.parse.quote(vault)}&file={urllib.parse.quote(path, safe='')}"


def excerpt(text: str, limit: int = 300) -> str:
    text = (text or '').strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(' ', 1)[0] + '…'


# ── topic data ────────────────────────────────────────────────────────────────

def parse_topic_md(path: Path) -> dict:
    """Parse a topics/*.md file → {title, meta, top_stories, post_slugs}."""
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()

    title = ''
    meta = ''
    top_stories = []       # first 4 ## headlines
    post_slugs = set()     # all [[posts/slug]] references

    for i, line in enumerate(lines):
        if line.startswith('# ') and not title:
            title = line[2:].strip()
        elif line.startswith('_') and 'постов' in line and not meta:
            meta = line.strip('_').strip()
        elif line.startswith('## ') and len(top_stories) < 4:
            top_stories.append(line[3:].strip())
        for m in re.finditer(r'\[\[posts/([^\]]+)\]\]', line):
            post_slugs.add(m.group(1))

    return {
        'title': title,
        'meta': meta,
        'top_stories': top_stories,
        'post_slugs': post_slugs,
    }


def load_topics() -> dict:
    """Returns {topic_id: {title, meta, top_stories, post_slugs}} for existing files.

    Used only as a source of executive summaries (top stories, header meta).
    Post→topic mapping comes from the classification JSON, not from these files.
    """
    result = {}
    for tid in TOPIC_ORDER:
        p = TOPICS_DIR / f'{tid}.md'
        if p.exists():
            data = parse_topic_md(p)
            if not data['title']:
                data['title'] = TOPIC_TITLES.get(tid, tid)
            result[tid] = data
    return result


def build_post_topic_map_from_classification(classification_path: Path) -> dict:
    """Returns {post_slug: [topic_id, ...]} from Stage 2 classification JSON.

    Source of truth for the post→topic mapping shown on the landing.
    """
    entries = json.loads(classification_path.read_text(encoding='utf-8'))
    mapping = {}
    for e in entries:
        author = e.get('author', '')
        post_id = e.get('id')
        if post_id is None:
            continue
        ps = f"{slug(author)}_{post_id}"
        topics = e.get('topics') or ['meta']
        mapping[ps] = [t for t in topics if t in TOPIC_TITLES]
    return mapping


def build_post_topic_map_from_wikilinks(topics: dict) -> dict:
    """Fallback: derive mapping from [[posts/slug]] wikilinks in topics/*.md."""
    mapping = {}
    for tid, tdata in topics.items():
        for s in tdata['post_slugs']:
            mapping.setdefault(s, []).append(tid)
    return mapping


# ── CSS ───────────────────────────────────────────────────────────────────────

CSS = """
:root {
  --bg: #ffffff; --fg: #111111; --muted: #6a6a6a;
  --line: #e5e5e5; --accent: #d72631; --card: #fafafa;
  --mono: ui-monospace, "IBM Plex Mono", "JetBrains Mono", Menlo, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Inter", "Helvetica Neue", Helvetica, Arial, sans-serif;
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #0a0a0a; --fg: #f0f0f0; --muted: #888; --line: #222; --card: #131313; --accent: #ff3a47; }
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: var(--sans); }
body { background-image: radial-gradient(var(--line) 1px, transparent 1px); background-size: 24px 24px; }
.wrap { max-width: 1100px; margin: 0 auto; padding: 64px 32px 96px; }

/* header */
header { border-bottom: 1px solid var(--line); padding-bottom: 32px; margin-bottom: 48px; }
h1 { font-family: var(--mono); font-size: clamp(48px, 9vw, 96px); line-height: 0.95;
     letter-spacing: -0.04em; margin: 0 0 12px; text-transform: uppercase; }
h1 .dot { color: var(--accent); }
.lead { font-family: var(--mono); font-size: 13px; letter-spacing: 0.02em; color: var(--muted); text-transform: uppercase; }
.meta { display: flex; flex-wrap: wrap; gap: 24px; margin-top: 24px; font-family: var(--mono); font-size: 12px; color: var(--muted); }
.meta b { color: var(--fg); font-weight: 600; }

/* topic chips */
.controls { display: flex; gap: 10px; margin: 32px 0 0; flex-wrap: wrap; }
.chip { font-family: var(--mono); font-size: 11px; padding: 6px 14px;
        border: 1px solid var(--line); border-radius: 999px;
        background: transparent; color: var(--fg); cursor: pointer;
        text-transform: uppercase; letter-spacing: 0.04em; transition: all .12s; }
.chip[aria-pressed="true"] { background: var(--fg); color: var(--bg); border-color: var(--fg); }

/* executive summaries */
.summaries { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
             gap: 16px; margin-bottom: 48px; }
.summary-card { border: 1px solid var(--line); background: var(--card);
                padding: 20px 20px 16px; border-radius: 4px; }
.summary-card.hidden { display: none; }
.summary-card .s-label { font-family: var(--mono); font-size: 10px; color: var(--accent);
                          text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px; }
.summary-card h3 { font-family: var(--mono); font-size: 15px; margin: 0 0 6px; letter-spacing: 0.01em; }
.summary-card .s-meta { font-family: var(--mono); font-size: 10px; color: var(--muted); margin-bottom: 12px; }
.summary-card ol { margin: 0 0 14px; padding-left: 18px; }
.summary-card ol li { font-size: 13px; line-height: 1.5; color: var(--fg); margin-bottom: 4px; }
.summary-card .s-link { font-family: var(--mono); font-size: 10px; text-transform: uppercase;
                         letter-spacing: 0.06em; color: var(--accent); text-decoration: none; }
.summary-card .s-link:hover { text-decoration: underline; }

/* post feed */
.feed { display: grid; gap: 20px; }
.card { border: 1px solid var(--line); background: var(--card);
        padding: 24px 24px 20px; border-radius: 4px;
        display: grid; grid-template-columns: 68px 1fr; gap: 24px; }
.card.hidden { display: none; }
.card .num { font-family: var(--mono); font-size: 10px; color: var(--muted); letter-spacing: 0.06em; }
.card .body { min-width: 0; }
.card h2 { font-family: var(--mono); font-size: 15px; margin: 0 0 8px;
           letter-spacing: 0.01em; word-break: break-word; }
.card h2 a { color: var(--fg); text-decoration: none; }
.card h2 a:hover { color: var(--accent); }
.card .info { font-family: var(--mono); font-size: 10px; color: var(--muted);
              letter-spacing: 0.04em; margin-bottom: 12px; }
.card .info b { color: var(--fg); font-weight: 600; }
.card .topic-tags { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 12px; }
.card .tag { font-family: var(--mono); font-size: 9px; padding: 2px 7px;
             border: 1px solid var(--line); border-radius: 999px; color: var(--muted);
             text-transform: uppercase; letter-spacing: 0.04em; }
.card p.text { font-size: 14px; line-height: 1.65; margin: 0 0 16px;
               white-space: pre-wrap; word-break: break-word; }
.card .actions { display: flex; gap: 10px; flex-wrap: wrap; }
.btn { font-family: var(--mono); font-size: 10px; padding: 7px 13px;
       border: 1px solid var(--fg); background: transparent; color: var(--fg);
       text-decoration: none; text-transform: uppercase; letter-spacing: 0.06em;
       cursor: pointer; border-radius: 2px; transition: all .1s; }
.btn:hover { background: var(--fg); color: var(--bg); }
.btn.primary { background: var(--fg); color: var(--bg); }
.btn.primary:hover { background: var(--accent); border-color: var(--accent); color: #fff; }

footer { margin-top: 80px; padding-top: 28px; border-top: 1px solid var(--line);
         font-family: var(--mono); font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
@media (max-width: 640px) {
  .wrap { padding: 32px 16px 64px; }
  .card { grid-template-columns: 1fr; padding: 16px; gap: 10px; }
  .summaries { grid-template-columns: 1fr; }
}
"""

JS = """
const chips   = document.querySelectorAll('.chip[data-topic]');
const cards   = document.querySelectorAll('.card[data-topics]');
const summaries = document.querySelectorAll('.summary-card[data-topic]');
let active = 'all';

function filter(topic) {
  active = topic;
  chips.forEach(c => c.setAttribute('aria-pressed', c.dataset.topic === topic));

  cards.forEach(card => {
    const topics = card.dataset.topics.split(' ');
    card.classList.toggle('hidden', topic !== 'all' && !topics.includes(topic));
  });

  summaries.forEach(s => {
    s.classList.toggle('hidden', topic !== 'all' && s.dataset.topic !== topic);
  });
}

chips.forEach(c => c.addEventListener('click', () => filter(c.dataset.topic)));
"""


# ── render ────────────────────────────────────────────────────────────────────

def render(messages: list, vault: str, classification_path: Path | None = None) -> str:
    messages = sorted(messages, key=lambda m: m.get('posted_at', ''), reverse=True)
    dates = [m.get('posted_at', '')[:10] for m in messages if m.get('posted_at')]
    period = f"{min(dates)} → {max(dates)}" if dates else ''

    # executive summary data — from topics/*.md
    topics = load_topics()
    # post→topic mapping — from classification JSON (preferred) or wikilinks fallback
    if classification_path and classification_path.exists():
        post_topic_map = build_post_topic_map_from_classification(classification_path)
    else:
        post_topic_map = build_post_topic_map_from_wikilinks(topics)

    # count posts per topic
    topic_counts = {tid: 0 for tid in TOPIC_ORDER}
    for m in messages:
        ps = f"{slug(m['author'])}_{m['id']}"
        for tid in post_topic_map.get(ps, []):
            topic_counts[tid] = topic_counts.get(tid, 0) + 1

    # chips — render for every topic with non-zero count
    total = len(messages)
    chips_html = [f'<button class="chip" data-topic="all" aria-pressed="true">All · {total}</button>']
    for tid in TOPIC_ORDER:
        cnt = topic_counts.get(tid, 0)
        if cnt == 0:
            continue
        title = topics[tid]['title'] if tid in topics else TOPIC_TITLES.get(tid, tid)
        chips_html.append(
            f'<button class="chip" data-topic="{tid}" aria-pressed="false">'
            f'{html.escape(title)} · {cnt}</button>'
        )

    # executive summary cards — only for topics with topics/*.md file
    summary_cards = []
    for tid in TOPIC_ORDER:
        if tid not in topics:
            continue
        t = topics[tid]
        obs = obsidian_url(vault, f'topics/{tid}')
        stories_html = ''.join(f'<li>{html.escape(s)}</li>' for s in t['top_stories'])
        summary_cards.append(f'''
<div class="summary-card" data-topic="{tid}">
  <div class="s-label">{html.escape(TOPIC_TITLES.get(tid, tid))}</div>
  <h3>{html.escape(t["title"])}</h3>
  <div class="s-meta">{html.escape(t["meta"])}</div>
  <ol>{stories_html}</ol>
  <a class="s-link" href="{obs}">Open in Obsidian →</a>
</div>''')

    # post cards
    cards_html = []
    for i, m in enumerate(messages, 1):
        ps = f"{slug(m['author'])}_{m['id']}"
        post_topics = post_topic_map.get(ps, [])
        topics_attr = ' '.join(post_topics) if post_topics else 'other'

        tag_html = ''.join(
            f'<span class="tag">{html.escape(TOPIC_TITLES.get(t, t))}</span>'
            for t in post_topics
        )

        posted = (m.get('posted_at') or '')[:16].replace('T', ' ')
        text = html.escape(excerpt(m.get('content') or ''))
        obs = obsidian_url(vault, f'posts/{ps}')
        tg = post_url(m)

        cards_html.append(f'''
<article class="card" data-topics="{topics_attr}">
  <div class="num">№{i:04d}</div>
  <div class="body">
    <h2><a href="{tg}" target="_blank" rel="noopener">{html.escape(m["author"])} · {m["id"]}</a></h2>
    <div class="info"><b>{html.escape(posted)}</b> · views {m.get("views", 0)} · fwd {m.get("retweets", 0)}</div>
    {f'<div class="topic-tags">{tag_html}</div>' if tag_html else ''}
    <p class="text">{text}</p>
    <div class="actions">
      <a class="btn primary" href="{obs}">Open in Obsidian</a>
      <a class="btn" href="{tg}" target="_blank" rel="noopener">Telegram</a>
    </div>
  </div>
</article>''')

    return f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Engineer Digest · {datetime.now().strftime('%Y-%m-%d')}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Engineer<span class="dot">.</span>Digest</h1>
    <div class="lead">Telegram → Obsidian · {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
    <div class="meta">
      <span><b>{total}</b> posts</span>
      <span><b>{len({m["author"] for m in messages})}</b> sources</span>
      <span><b>{period}</b></span>
    </div>
    <div class="controls">{''.join(chips_html)}</div>
  </header>

  <section class="summaries">
    {''.join(summary_cards)}
  </section>

  <main class="feed">
    {''.join(cards_html)}
  </main>

  <footer>nothing-design · subtract don't add · {total} entries</footer>
</div>
<script>{JS}</script>
</body>
</html>
'''


def main():
    p = argparse.ArgumentParser()
    p.add_argument('json_path')
    p.add_argument('--classification',
                   help='Path to classification JSON. If provided, post→topic mapping comes from it.')
    p.add_argument('--out', default=str(PROJECT_ROOT / 'digest' / 'landing.html'))
    p.add_argument('--vault', default='digest')
    args = p.parse_args()

    messages = json.loads(Path(args.json_path).read_text(encoding='utf-8'))
    classification_path = Path(args.classification) if args.classification else None
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(messages, args.vault, classification_path), encoding='utf-8')
    print(f'OK: {out} ({len(messages)} posts)')


if __name__ == '__main__':
    main()
