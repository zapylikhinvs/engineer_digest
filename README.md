# Engineer Digest

Telegram → тематический дайджест в Obsidian.

Парсит каналы за период, классифицирует посты двумя LLM-агентами и собирает vault с навигацией по темам + HTML-лендинг в Nothing-design стиле.

## Быстрый старт

```bash
pip install -r requirements.txt
cp .env.example .env          # заполни API_ID, API_HASH, PHONE
```

Добавь каналы в `channels.txt` (по одному `@username` или числовому ID на строку).

```bash
# Дайджест за последние 7 дней
/digest

# Дайджест за конкретный период
/digest 2026-05-04 2026-05-11
```

Открой `digest/` как vault в Obsidian. Лендинг: `open digest/landing.html`.

## Получение Telegram API ключей

1. Зайди на https://my.telegram.org
2. API development tools → создай приложение
3. Скопируй `API ID` и `API Hash` в `.env`

## Архитектура

```
channels.txt
    ↓
run_parser.py (Telethon)
    ↓ channels_<start>_<end>.json
    ↓
/digest (Claude Code slash-команда)
    ├── build_digest.py posts     → digest/posts/<author>_<id>.md
    │
    ├── Stage 1: post-classifier (Haiku, параллельные батчи по 30)
    │   5 меток: models / research / tools / products / other
    │
    ├── Нормализатор (Python)
    │   research→methods, tools/cli_tools/ai_agents→dev_tools
    │   other и low-confidence → очередь Stage 2
    │
    ├── Stage 2: post-verifier (Sonnet, параллельные батчи по 20)
    │   other → ecosystem vs meta
    │   low-confidence → уточнение технических категорий
    │
    ├── topic-writer × 6 (Haiku, параллельно)
    │   → digest/topics/<topic>.md
    │
    ├── build_digest.py index     → digest/digest_<date>.md
    └── render_html.py            → digest/landing.html
```

## Тематики

| ID | Название | Что входит |
|---|---|---|
| `models` | Модели | Релизы LLM, веса, бенчмарки, цены |
| `methods` | Методы | Алгоритмы, RL, RAG, prompting, arxiv |
| `dev_tools` | Инструменты | CLI, SDK, фреймворки, MCP, IDE-плагины |
| `products` | Продукты | Готовые AI-продукты для пользователей |
| `ecosystem` | Индустрия | Сделки, найм, конференции, образование |
| `meta` | Оффтоп | Мемы, реклама, пустые посты |

Пост может получить до 2 тем, если содержит факты из разных слоёв.

## Структура проекта

```
telegram_parser.py          — TelegramChannelParser (Telethon)
scripts/
  run_parser.py             — CLI-обёртка парсера
  build_digest.py           — JSON → markdown (posts + index)
  render_html.py            — JSON + classification → landing.html
.claude/
  commands/digest.md        — оркестратор /digest
  agents/post-classifier.md — Stage 1 Haiku классификатор
  agents/post-verifier.md   — Stage 2 Sonnet верификатор
  agents/topic-writer.md    — Haiku редактор тематик
channels.txt                — список источников
digest/                     — Obsidian vault (в .gitignore: posts/, topics/)
```

## Требования

- Python 3.11+
- Telegram аккаунт (не бот)
- Claude Code с доступом к Haiku и Sonnet
