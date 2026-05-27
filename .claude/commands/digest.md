---
description: Спарсить каналы и собрать тематический дайджест в digest/
argument-hint: "[start_date] [end_date]"
allowed-tools: Bash, Read, Write, Agent
---

# /digest

Аргументы: $ARGUMENTS. Если пусто — последние 7 дней.

Пайплайн: парсинг → файлы постов → Stage 1 (Haiku массовая классификация) → Stage 2 (Sonnet верификация неуверенных) → темы → корневой файл → лендинг.

## Шаги

1. **Парсинг.** Запусти:
   - Без аргументов: `python scripts/run_parser.py --days 7`
   - С двумя датами `YYYY-MM-DD YYYY-MM-DD`: `python scripts/run_parser.py --start <start> --end <end>`

   В последней строке stdout будет путь к JSON-файлу (`channels_<start>_<end>.json`). Запомни его как `$JSON`.

2. **Файлы постов.** `python scripts/build_digest.py posts $JSON`
   — создаст `digest/posts/<author>_<id>.md` на каждый пост.

3. **Stage 1 — массовая классификация (параллельно).** Прочитай `$JSON`. Раздели массив постов на батчи по 30 штук. Для каждого батча:
   - Запиши батч во временный файл `/tmp/digest_batch_<i>.json` (только поля `id`, `author`, `content`, `posted_at`).
   - Запусти sub-agent `post-classifier` с инструкцией: «Прочитай `/tmp/digest_batch_<i>.json`, запиши результат в `/tmp/digest_stage1_<i>.json`».
   - **Все батчи запускай в одном сообщении параллельно** (несколько Agent-вызовов).

   После завершения всех агентов слей `/tmp/digest_stage1_*.json` в один массив, сохрани как `/tmp/digest_stage1.json`.

4. **Stage 1.5 — нормализация меток.** Haiku часто возвращает старые метки (`other`, `research`, `ai_agents`, `cli_tools`, `dev_lifehacks`). После слияния батчей примени ремаппинг Python-кодом:
   ```python
   REMAP = {'other':'meta','research':'methods','ai_agents':'dev_tools',
            'cli_tools':'dev_tools','dev_lifehacks':'methods'}
   VALID = {'models','methods','dev_tools','products','ecosystem','meta'}
   for p in stage1:
       new_topics, was_remapped = [], False
       for t in p.get('topics', ['meta']):
           if t in REMAP: new_topics.append(REMAP[t]); was_remapped = True
           elif t in VALID: new_topics.append(t)
           else: new_topics.append('meta'); was_remapped = True
       p['topics'] = list(dict.fromkeys(new_topics))[:2]  # deduplicate, max 2
       if was_remapped: p['confidence'] = 'low'
       elif 'confidence' not in p: p['confidence'] = 'high'
   ```
   Сохрани как `/tmp/digest_stage1.json`.

4b. **Stage 2 — верификация неуверенных (параллельно).** Из `/tmp/digest_stage1.json` отфильтруй посты, где `confidence == "low"` ИЛИ `"meta" in topics`. Это кандидаты на перепроверку Sonnet.

   - Если таких постов 0 — пропусти этот шаг и используй stage1 как финальный (`cp /tmp/digest_stage1.json /tmp/digest_classification.json`).
   - Иначе: подтяни полный `content` и `posted_at` из `$JSON` для каждого кандидата, упакуй в объекты вида `{id, author, content, posted_at, stage1: {topics, confidence, summary_1line}}`. Раздели на батчи по 20. Запиши `/tmp/digest_verify_batch_<i>.json`.
   - Для каждого батча запусти sub-agent `general-purpose` с промптом ниже. **Все батчи параллельно в одном сообщении.**

     Промпт для каждого батча (подставь `<i>`):
     ```
     Ты — верификатор Stage 2. Прочитай /tmp/digest_verify_batch_<i>.json (массив объектов с полем stage1).
     Таксономия — 6 MECE тем (ось: слой AI-стека):
       models — артефакт-модель (релиз LLM, веса, бенчмарк, цена, контекст)
       methods — алгоритм/техника (обучение, RL, RAG, prompting, arxiv)
       dev_tools — софт для разработчика (CLI, SDK, фреймворк, MCP, IDE-плагин)
       products — готовый AI-продукт для конечного пользователя
       ecosystem — нетехн. контекст (сделки, найм, регуляции, образование, конференции, мнения)
       meta — мем, реклама, поздравление, пустой пост, оффтоп
     Decision tree: 1.мем/пустой→meta 2.артефакт-модель→models 3.алгоритм→methods 4.инструмент разработчика→dev_tools 5.продукт для пользователя→products 6.иначе→ecosystem
     До 2 тем только если в посте ДВЕ разные фактологические единицы из разных слоёв.
     Читай ПОЛНЫЙ content. Stage 1 агрессивно ставил meta — переклассифицируй если есть технич. содержание.
     ВАЖНО: сначала прочитай /tmp/digest_stage2_<i>.json (он существует), затем запиши в него результат.
     Формат вывода — JSON-массив, никакого текста вне JSON:
     [{"id":123,"author":"@foo","topics":["models"],"confidence":"high","summary_1line":"..."}]
     summary_1line — одно предложение на русском до 140 символов с конкретикой (названия, цифры).
     ```
   - Слей `/tmp/digest_stage2_*.json`. Финальная классификация: для каждого поста из `/tmp/digest_stage1.json` — если он был в Stage 2, бери результат оттуда (по `id`), иначе оставляй Stage 1. Сохрани слитый результат как `/tmp/digest_classification.json`.

5. **Файлы тематик (параллельно).** Сгруппируй `/tmp/digest_classification.json` по теме (`topics` — массив, пост может попасть в 2 группы). Для каждой непустой темы:
   - Собери JSON-массив постов этой темы (объедини данные из `$JSON` и классификации, добавь поле `url` из `https://t.me/<author>/<id>` для `@username` или `https://t.me/c/<id_без_-100>/<msg_id>` для числовых ID).
   - Запиши в `/tmp/digest_topic_<topic_id>.json`.
   - Запусти sub-agent `topic-writer`. В промпте: `topic_id`, `topic_title` (из `build_digest.py:TOPIC_TITLES`), путь к JSON, путь назначения `digest/topics/<topic_id>.md`.
   - **Все темы — в одном сообщении параллельно.**

6. **Корневой файл.** `python scripts/build_digest.py index $JSON /tmp/digest_classification.json`
   — создаст `digest/digest_<сегодня>.md` с TOC и счётчиками.

7. **Лендинг.** `python scripts/render_html.py $JSON --classification /tmp/digest_classification.json`
   — пересоберёт `digest/landing.html` из свежих данных + классификация.

8. **Отчёт пользователю.** Выведи:
   - Путь к `digest/digest_<date>.md`.
   - Путь к `digest/landing.html`.
   - Сколько постов всего, сколько каналов.
   - Распределение по темам: `{topic_id: count}` из classification.
   - Сколько постов перепроверил Stage 2 и сколько из них переклассифицировал.
   - `obsidian://open?vault=digest&file=digest_<date>` — кликабельная ссылка.
   - Команду для открытия лендинга: `open digest/landing.html`.

## Заметки

- Если парсер падает на одном источнике — игнорируем, идём дальше.
- Если `post-classifier` или `post-verifier` вернул кривой JSON — пропусти соответствующий батч и продолжай.
- Тематики и их заголовки фиксированы — см. `scripts/build_digest.py:TOPIC_TITLES`.
- `post-classifier` работает по жёсткому decision tree (см. `.claude/agents/post-classifier.md`). Не вмешивайся в его логику.
