"""
Рендер JSON → markdown vault (digest/).

Используется slash-командой /digest. Делает только механическую работу
(рендер файлов постов и корневого digest_<date>.md). Сами выжимки и
файлы topics/*.md пишут sub-agent'ы Claude Code.

CLI:
  python scripts/build_digest.py posts <json_path>
      → создаёт digest/posts/<author>_<id>.md для каждого поста.
  python scripts/build_digest.py index <json_path> <classification_json>
      → создаёт digest/digest_<YYYY-MM-DD>.md (обзорный файл с TOC).
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DIGEST_DIR = PROJECT_ROOT / 'digest'
POSTS_DIR = DIGEST_DIR / 'posts'
TOPICS_DIR = DIGEST_DIR / 'topics'

TOPIC_TITLES = {
    'models':    'Модели',
    'methods':   'Методы и алгоритмы',
    'dev_tools': 'Инструменты разработчика',
    'products':  'Продукты и агенты',
    'ecosystem': 'Индустрия и экосистема',
    'meta':      'Оффтоп',
}


def slug(s: str) -> str:
    s = str(s).lstrip('@')
    return re.sub(r'[^A-Za-z0-9_\-]', '_', s)


def post_filename(msg: dict) -> str:
    return f"{slug(msg['author'])}_{msg['id']}.md"


def post_url(msg: dict) -> str:
    author = str(msg['author']).lstrip('@')
    if author.lstrip('-').isdigit():
        author_clean = author.lstrip('-').removeprefix('100')
        return f"https://t.me/c/{author_clean}/{msg['id']}"
    return f"https://t.me/{author}/{msg['id']}"


def render_post(msg: dict) -> str:
    posted = msg.get('posted_at', '')
    try:
        posted_human = datetime.fromisoformat(posted.replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M')
    except Exception:
        posted_human = posted

    links = msg.get('link') or []
    content = (msg.get('content') or '').strip()

    parts = [
        '---',
        f"id: {msg['id']}",
        f'author: "{msg["author"]}"',
        f"posted_at: {posted}",
        f"views: {msg.get('views', 0)}",
        f"url: {post_url(msg)}",
        '---',
        '',
        f"# {msg['author']} · {msg['id']}",
        '',
        f"_Posted: {posted_human} · views: {msg.get('views', 0)} · forwards: {msg.get('retweets', 0)}_",
        '',
        content if content else '_(empty)_',
        '',
    ]
    if links:
        parts.append('**Ссылки:**')
        parts.extend(f'- {l}' for l in links)
        parts.append('')
    return '\n'.join(parts)


def cmd_posts(json_path: Path):
    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    messages = json.loads(json_path.read_text(encoding='utf-8'))
    for msg in messages:
        (POSTS_DIR / post_filename(msg)).write_text(render_post(msg), encoding='utf-8')
    print(f'OK: wrote {len(messages)} post files → {POSTS_DIR}')


def cmd_index(json_path: Path, classification_path: Path):
    DIGEST_DIR.mkdir(parents=True, exist_ok=True)
    messages = {str(m['id']) + '|' + str(m['author']): m
                for m in json.loads(json_path.read_text(encoding='utf-8'))}
    classification = json.loads(classification_path.read_text(encoding='utf-8'))

    by_topic = defaultdict(list)
    authors = set()
    for entry in classification:
        key = str(entry['id']) + '|' + str(entry.get('author', ''))
        msg = messages.get(key) or next(
            (m for m in messages.values() if m['id'] == entry['id']), None
        )
        if not msg:
            continue
        authors.add(msg['author'])
        for t in entry.get('topics') or ['meta']:
            by_topic[t].append((msg, entry.get('summary_1line', '')))

    dates = sorted(m.get('posted_at', '') for m in messages.values() if m.get('posted_at'))
    period = ''
    if dates:
        start = dates[0][:10]
        end = dates[-1][:10]
        period = f"{start} → {end}"

    today = datetime.now().strftime('%Y-%m-%d')
    out = DIGEST_DIR / f'digest_{today}.md'

    lines = [
        f'# Digest · {today}',
        '',
        f'> {len(authors)} источников · {len(messages)} постов · период {period}',
        '',
        '## Темы',
        '',
    ]
    for topic_id, title in TOPIC_TITLES.items():
        count = len(by_topic.get(topic_id, []))
        if count == 0:
            continue
        lines.append(f'- [[topics/{topic_id}|{title}]] — {count}')
    lines += ['', '## Источники', '']
    for a, c in Counter(m['author'] for m in messages.values()).most_common():
        lines.append(f'- {a} — {c}')
    lines += [
        '',
        '---',
        '',
        f'_Открыть в Obsidian:_ `obsidian://open?vault=digest&file=digest_{today}`',
        '',
    ]
    out.write_text('\n'.join(lines), encoding='utf-8')
    print(f'OK: {out}')


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    sp = sub.add_parser('posts'); sp.add_argument('json_path')
    si = sub.add_parser('index')
    si.add_argument('json_path'); si.add_argument('classification_path')
    args = p.parse_args()

    if args.cmd == 'posts':
        cmd_posts(Path(args.json_path))
    elif args.cmd == 'index':
        cmd_index(Path(args.json_path), Path(args.classification_path))


if __name__ == '__main__':
    main()
