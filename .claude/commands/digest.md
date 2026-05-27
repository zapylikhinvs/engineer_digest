---
description: Спарсить каналы и собрать тематический дайджест в digest/
argument-hint: "[start_date] [end_date]"
allowed-tools: Bash, Read, Write, Agent
---

# /digest

Аргументы: $ARGUMENTS. Если пусто — последние 7 дней.

Пайплайн: парсинг → файлы постов → Stage 1 Haiku (технические слои) → нормализация → Stage 2 Sonnet (other→ecosystem/meta + low verification) → темы → корневой файл → лендинг.

## Шаги

### 1. Парсинг

- Без аргументов: `python scripts/run_parser.py --days 7`
- С датами: `python scripts/run_parser.py --start <start> --end <end>`

Последняя строка stdout — путь к JSON (`channels_<start>_<end>.json`). Запомни как `$JSON`.

### 2. Файлы постов

`python scripts/build_digest.py posts $JSON`

### 3. Stage 1 — Haiku классификация (параллельно)

Прочитай `$JSON`. Раздели на батчи по 30 постов. Для каждого батча:
- Запиши в `/tmp/digest_batch_<i>.json` только поля `id`, `author`, `content`, `posted_at`.
- Создай пустой файл `/tmp/digest_stage1_<i>.json` (`touch`).
- Запусти sub-agent `post-classifier`: «Прочитай `/tmp/digest_batch_<i>.json`, запиши результат в `/tmp/digest_stage1_<i>.json`».

**Все батчи — в одном сообщении параллельно.**

После завершения слей все `/tmp/digest_stage1_*.json` в один массив.

### 4. Нормализация меток

Haiku использует короткие метки (`tools`, `research`), которые нужно привести к финальной таксономии. Примени к объединённому массиву:

```python
# Все известные Haiku-метки → финальная таксономия.
# Haiku никогда не пишет confidence — ставим сами.
# Remapped посты помечаем low → уходят в Stage 2.
REMAP = {
    'research':     'methods',
    'tools':        'dev_tools',
    'cli_tools':    'dev_tools',
    'ai_agents':    'dev_tools',   # Haiku так называет agent frameworks
    'dev_lifehacks':'methods',
    # 'other' оставляем как есть — Stage 2 делит на ecosystem/meta
}
VALID = {'models', 'methods', 'dev_tools', 'products', 'other'}

for p in stage1:
    new_topics, was_remapped = [], False
    for t in p.get('topics', ['other']):
        if t in REMAP:
            new_topics.append(REMAP[t]); was_remapped = True
        elif t in VALID:
            new_topics.append(t)
        else:
            new_topics.append('other'); was_remapped = True
    p['topics'] = list(dict.fromkeys(new_topics))[:2]
    # confidence ставим всегда сами (Haiku его не пишет надёжно)
    p['confidence'] = 'low' if was_remapped else 'high'
```

Сохрани как `/tmp/digest_stage1.json`.

### 5. Stage 2 — Sonnet верификация (параллельно)

Отфильтруй кандидатов: посты с `"other" in topics` ИЛИ `confidence == "low"`.

Если кандидатов 0 — скопируй stage1 как финальный и перейди к шагу 6.

Для каждого кандидата подтяни полный `content` и `posted_at` из `$JSON`. Упакуй:
```json
{"id":..., "author":..., "content":"...", "posted_at":"...",
 "stage1": {"topics":[...], "confidence":"...", "summary_1line":"..."}}
```

Раздели на батчи по 20. Для каждого батча:
- Запиши в `/tmp/digest_verify_batch_<i>.json`.
- Создай пустой `/tmp/digest_stage2_<i>.json`.
- Запусти sub-agent `general-purpose` с промптом (подставь `<i>`):

```
Ты — верификатор Stage 2. Прочитай /tmp/digest_verify_batch_<i>.json.

Финальная таксономия:
  models    — артефакт-модель (релиз LLM, веса, бенчмарк, цена, контекст)
  methods   — алгоритм/техника (обучение, RL, RAG, prompting, arxiv)
  dev_tools — софт для разработчика (CLI, SDK, фреймворк, MCP)
  products  — готовый AI-продукт для конечного пользователя
  ecosystem — содержательный нетехнический контент (сделки, найм, конференции, образование, мнения)
  meta      — шум (мем, реклама, поздравление, пустой пост, оффтоп)

Задача A — посты с topics:["other"]:
  ecosystem если: конкретная сделка/компания/конференция/курс/мнение лидера.
  meta если: мем, пустой, реклама, личное, шутка.

Задача Б — посты с confidence:"low" в технических темах:
  Перечитай content, уточни тему, подними до high если уверен.

Переименования из Stage 1: research→methods, tools→dev_tools (если встретишь).

ВАЖНО: прочитай /tmp/digest_stage2_<i>.json перед записью.
Запиши результат в /tmp/digest_stage2_<i>.json — JSON-массив, никакого текста вне JSON:
[{"id":123,"author":"@foo","topics":["ecosystem"],"confidence":"high","summary_1line":"..."}]
summary_1line — одно предложение на русском до 140 символов с конкретикой.
```

**Все батчи — в одном сообщении параллельно.**

После завершения: слей `/tmp/digest_stage2_*.json`. Финальная классификация — для каждого поста из stage1: если был в stage2, бери оттуда (по `id`), иначе из stage1. Сохрани как `/tmp/digest_classification.json`.

### 6. Файлы тематик (параллельно)

Сгруппируй `/tmp/digest_classification.json` по теме. Для каждой непустой темы:
- Подтяни данные из `$JSON` + classification, добавь `url`:
  - `@username` → `https://t.me/<username>/<id>`
  - числовой ID → `https://t.me/c/<id_без_-100>/<msg_id>`
- Запиши в `/tmp/digest_topic_<topic_id>.json`.
- Создай пустой `digest/topics/<topic_id>.md`.
- Запусти sub-agent `topic-writer`. Промпт: `topic_id`, `topic_title` (из `build_digest.py:TOPIC_TITLES`), путь к JSON, путь назначения.

**Все темы — в одном сообщении параллельно.**

### 7. Корневой файл

`python scripts/build_digest.py index $JSON /tmp/digest_classification.json`

### 8. Лендинг

`python scripts/render_html.py $JSON --classification /tmp/digest_classification.json`

### 9. Отчёт

Выведи:
- Пути к `digest/digest_<date>.md` и `digest/landing.html`.
- Всего постов / каналов.
- Распределение по темам: `{topic_id: count}`.
- Сколько постов ушло в Stage 2, сколько переклассифицировано.
- `obsidian://open?vault=digest&file=digest_<date>`
- `open digest/landing.html`

## Заметки

- Если парсер падает на источнике — игнорируй, идём дальше.
- Если агент вернул кривой JSON — пропусти батч.
- `post-classifier` использует 5 меток (`models/research/tools/products/other`). Нормализация на шаге 4.
- Финальная таксономия — 6 меток (`models/methods/dev_tools/products/ecosystem/meta`).
- `TOPIC_TITLES` — в `scripts/build_digest.py`.
