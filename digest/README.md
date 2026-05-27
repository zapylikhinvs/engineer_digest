# Digest vault

Эта папка — самостоятельный Obsidian-vault. Внутри:

- `digest_<YYYY-MM-DD>.md` — обзорный файл с TOC и счётчиками.
- `topics/<topic>.md` — раздел по одной тематике (выжимки + wikilinks).
- `posts/<author>_<id>.md` — полный текст каждого поста.

## Как открыть в Obsidian

1. Obsidian → `Open folder as vault`.
2. Выбери эту папку (`engineer_digest/digest`).
3. Кликни по `digest_<date>.md` — внутри wikilinks `[[topics/...]]` и
   `[[posts/...]]` соберут граф автоматически.

Если назовёшь vault `digest`, кнопка вида
`obsidian://open?vault=digest&file=digest_2026-05-11` в корневом файле
будет открывать его одним кликом из любого браузера.

## Как обновлять

Запусти `/digest` в Claude Code из корня проекта `engineer_digest/`.
Это перепарсит каналы и сгенерит свежий комплект файлов.
Старые `posts/*.md` остаются — vault накапливается.
