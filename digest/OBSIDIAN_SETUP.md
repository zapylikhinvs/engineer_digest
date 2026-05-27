# Obsidian в стиле Nothing-design

Минимальная настройка vault, чтобы он визуально совпадал с лендингом
`digest/landing.html`.

## 1. Открыть как vault

`Open folder as vault` → выбери `/Users/vladislavzapylihin/engineer_digest/digest`.
**Имя vault должно быть `digest`** — иначе `obsidian://` ссылки с лендинга
не сработают.

## 2. Тема

Settings → Appearance → Themes → `Manage` → найди и установи **Minimal**.
Активируй её.

## 3. Плагин Style Settings

Settings → Community plugins → `Browse` → найди `Style Settings`, установи и
включи.

Появится новая вкладка `Style Settings` в настройках. Открой её.

### Minimal Theme → Typography

- Body font: `Inter` (если нет — оставь системный)
- Headings font: `IBM Plex Mono` (или любой monospace)
- Body font size: `15`
- Line height: `1.7`

### Minimal Theme → Colors

- Color scheme: `Light` / `Dark` — на выбор, обе работают
- Accent color: `#d72631` (light) или `#ff3a47` (dark) — совпадает с лендингом
- Background contrast: минимальный
- Отключить «Colorful headings»

### Minimal Theme → Layout

- Readable line length: 80ch
- Show inline title: on
- Tab style: minimal

## 4. Шрифты (опционально)

Если хочешь идентичную типографику — установи в систему:

- `Inter` — https://rsms.me/inter/
- `IBM Plex Mono` — https://www.ibm.com/plex/

После установки перезапусти Obsidian.

## 5. Граф

Settings → Core plugins → `Graph view` (вкл.).
В графе включить группы:
- `path:topics/` — цвет accent
- `path:posts/` — цвет muted

Тогда видно, как обзор → тематика → пост связаны.

## 6. Проверь связку с лендингом

Открой `digest/landing.html` двойным кликом. На любой карточке нажми
`Open in Obsidian` — должен открыться соответствующий пост в твоём vault.

Если не открывается:
1. Vault точно называется `digest`? Settings → About → Vault name.
2. В URL карточки используется `vault=digest` — проверь в исходнике HTML.
3. macOS может спросить разрешение открыть Obsidian — подтверди.
