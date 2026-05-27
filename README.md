# Парсер Telegram каналов

Мощный и гибкий парсер для извлечения данных из Telegram каналов с использованием библиотеки Telethon.

## 📋 Содержание

- [Возможности](#возможности)
- [Требования](#требования)
- [Установка](#установка)
- [Получение API ключей](#получение-api-ключей)
- [Быстрый старт](#быстрый-старт)
- [Подробное руководство](#подробное-руководство)
- [Примеры использования](#примеры-использования)
- [API Reference](#api-reference)
- [Часто задаваемые вопросы](#часто-задаваемые-вопросы)
- [Устранение неполадок](#устранение-неполадок)
- [Лицензия](#лицензия)

## 🎯 Возможности

- ✅ Парсинг сообщений из публичных и приватных каналов
- ✅ Получение детальной информации о каналах
- ✅ Поиск сообщений по ключевым словам
- ✅ Скачивание медиа файлов (фото, видео, документы)
- ✅ Экспорт данных в JSON и CSV форматы
- ✅ Получение списка участников (для групп)
- ✅ Фильтрация по дате, ID сообщений
- ✅ Поддержка асинхронной работы
- ✅ Обработка больших объемов данных
- ✅ Автоматическое сохранение сессии

## 📦 Требования

- Python 3.7 или выше
- Telegram аккаунт
- API ID и API Hash из my.telegram.org

## 🔧 Установка

### Шаг 1: Клонирование репозитория

```bash
git clone <your-repository-url>
cd telegram_parser
```

### Шаг 2: Установка зависимостей

```bash
pip install telethon
```

Или создайте виртуальное окружение (рекомендуется):

```bash
# Создание виртуального окружения
python -m venv venv

# Активация (Windows)
venv\Scripts\activate

# Активация (macOS/Linux)
source venv/bin/activate

# Установка зависимостей
pip install telethon
```

### Шаг 3: Создание файла requirements.txt

```bash
pip freeze > requirements.txt
```

## 🔑 Получение API ключей

1. Перейдите на https://my.telegram.org
2. Войдите используя ваш номер телефона
3. Выберите "API development tools"
4. Заполните форму (если это первый раз):
   - App title: любое название
   - Short name: короткое название
   - Platform: Desktop
5. Скопируйте **API ID** и **API Hash**

⚠️ **ВАЖНО**: Никогда не публикуйте ваши API ключи!

## 🚀 Быстрый старт

### 1. Настройка конфигурации

Откройте файл `telegram_parser.py` и замените значения в функции `main()`:

```python
API_ID = 12345678  # Ваш API ID
API_HASH = 'your_api_hash_here'  # Ваш API Hash
PHONE = '+1234567890'  # Ваш номер телефона в международном формате
CHANNEL_USERNAME = '@channelname'  # Имя канала для парсинга
```

### 2. Первый запуск

```bash
python telegram_parser.py
```

При первом запуске вам будет предложено:
1. Ввести код подтверждения из Telegram
2. Если включена двухфакторная аутентификация - ввести пароль

После успешной авторизации создастся файл сессии `parser_session.session`, который сохранит вашу авторизацию.

## 📚 Подробное руководство

### Инициализация парсера

```python
from telegram_parser import TelegramChannelParser
import asyncio

async def my_parser():
    parser = TelegramChannelParser(
        api_id=YOUR_API_ID,
        api_hash='YOUR_API_HASH',
        phone='+1234567890',
        session_name='my_session'  # Опционально
    )
    
    await parser.start()
    # Ваш код здесь
    await parser.stop()

asyncio.run(my_parser())
```

### Получение информации о канале

```python
channel_info = await parser.get_channel_info('@channelname')
print(f"Название: {channel_info['title']}")
print(f"Подписчиков: {channel_info['participants_count']}")
print(f"Описание: {channel_info['about']}")
```

### Парсинг сообщений

#### Базовый парсинг

```python
# Получить все сообщения
messages = await parser.parse_messages('@channelname')

# Получить последние 100 сообщений
messages = await parser.parse_messages('@channelname', limit=100)
```

#### Продвинутый парсинг

```python
from datetime import datetime, timedelta

# Сообщения за последнюю неделю
week_ago = datetime.now() - timedelta(days=7)
messages = await parser.parse_messages(
    '@channelname',
    offset_date=week_ago
)

# Сообщения с определенного ID
messages = await parser.parse_messages(
    '@channelname',
    min_id=1000,
    max_id=2000
)

# Сообщения в обратном порядке (от старых к новым)
messages = await parser.parse_messages(
    '@channelname',
    limit=100,
    reverse=True
)
```

### Поиск сообщений

```python
# Поиск по ключевому слову
results = await parser.search_messages(
    '@channelname',
    query='python',
    limit=50
)

for msg in results:
    print(f"ID: {msg['id']}, Текст: {msg['text'][:50]}...")
```

### Скачивание медиа

```python
# Скачать медиа из конкретного сообщения
file_path = await parser.download_media(
    '@channelname',
    message_id=12345,
    path='downloads/'
)

if file_path:
    print(f"Файл сохранен: {file_path}")
```

### Экспорт данных

```python
# Экспорт в JSON
await parser.export_to_json(messages, 'output.json')

# Экспорт в CSV
await parser.export_to_csv(messages, 'output.csv')
```

### Получение участников

```python
# Работает только для групп и мегагрупп
participants = await parser.get_channel_participants(
    '@groupname',
    limit=1000
)

for user in participants:
    print(f"@{user['username']}: {user['first_name']} {user['last_name']}")
```

## 💡 Примеры использования

### Пример 1: Мониторинг новых сообщений

```python
async def monitor_channel():
    parser = TelegramChannelParser(API_ID, API_HASH, PHONE)
    await parser.start()
    
    # Получаем ID последнего сообщения
    messages = await parser.parse_messages('@channelname', limit=1)
    last_id = messages[0]['id'] if messages else 0
    
    print(f"Начинаем мониторинг с ID: {last_id}")
    
    while True:
        # Проверяем новые сообщения каждые 60 секунд
        await asyncio.sleep(60)
        
        new_messages = await parser.parse_messages(
            '@channelname',
            min_id=last_id
        )
        
        if new_messages:
            print(f"Новых сообщений: {len(new_messages)}")
            for msg in new_messages:
                print(f"  [{msg['date']}] {msg['text'][:100]}")
            
            last_id = new_messages[0]['id']
    
    await parser.stop()

asyncio.run(monitor_channel())
```

### Пример 2: Анализ популярности постов

```python
async def analyze_posts():
    parser = TelegramChannelParser(API_ID, API_HASH, PHONE)
    await parser.start()
    
    messages = await parser.parse_messages('@channelname', limit=100)
    
    # Сортируем по просмотрам
    sorted_messages = sorted(messages, key=lambda x: x['views'] or 0, reverse=True)
    
    print("Топ-10 самых популярных постов:")
    for i, msg in enumerate(sorted_messages[:10], 1):
        print(f"{i}. Просмотров: {msg['views']}, Репостов: {msg['forwards']}")
        print(f"   Текст: {msg['text'][:100]}...\n")
    
    await parser.stop()

asyncio.run(analyze_posts())
```

### Пример 3: Сбор медиа файлов

```python
async def download_all_media():
    parser = TelegramChannelParser(API_ID, API_HASH, PHONE)
    await parser.start()
    
    messages = await parser.parse_messages('@channelname', limit=50)
    
    downloaded = 0
    for msg in messages:
        if msg['media_type'] == 'photo':
            file_path = await parser.download_media(
                '@channelname',
                msg['id'],
                path='photos/'
            )
            if file_path:
                downloaded += 1
    
    print(f"Скачано фотографий: {downloaded}")
    
    await parser.stop()

asyncio.run(download_all_media())
```

### Пример 4: Экспорт с фильтрацией

```python
async def export_filtered():
    parser = TelegramChannelParser(API_ID, API_HASH, PHONE)
    await parser.start()
    
    messages = await parser.parse_messages('@channelname', limit=1000)
    
    # Фильтруем сообщения с более чем 1000 просмотров
    popular_messages = [
        msg for msg in messages 
        if msg['views'] and msg['views'] > 1000
    ]
    
    print(f"Найдено популярных сообщений: {len(popular_messages)}")
    
    await parser.export_to_json(popular_messages, 'popular_messages.json')
    
    await parser.stop()

asyncio.run(export_filtered())
```

## 📖 API Reference

### Класс `TelegramChannelParser`

#### `__init__(api_id, api_hash, phone, session_name='parser_session')`

Инициализация парсера.

**Параметры:**
- `api_id` (int): API ID из my.telegram.org
- `api_hash` (str): API Hash из my.telegram.org
- `phone` (str): Номер телефона в международном формате
- `session_name` (str): Имя файла сессии (по умолчанию 'parser_session')

#### `async start()`

Запуск клиента и авторизация.

#### `async stop()`

Остановка клиента и отключение.

#### `async get_channel_info(channel_username)`

Получение информации о канале.

**Параметры:**
- `channel_username` (str): Имя канала (с @ или без)

**Возвращает:** Dict с информацией о канале

#### `async parse_messages(channel_username, limit=None, min_id=0, max_id=0, offset_date=None, reverse=False)`

Парсинг сообщений из канала.

**Параметры:**
- `channel_username` (str): Имя канала
- `limit` (int, optional): Максимальное количество сообщений
- `min_id` (int): Минимальный ID сообщения
- `max_id` (int): Максимальный ID сообщения
- `offset_date` (datetime, optional): Дата, с которой начинать парсинг
- `reverse` (bool): Парсить в обратном порядке

**Возвращает:** List[Dict] со списком сообщений

#### `async download_media(channel_username, message_id, path='downloads/')`

Скачивание медиа файла.

**Параметры:**
- `channel_username` (str): Имя канала
- `message_id` (int): ID сообщения
- `path` (str): Путь для сохранения

**Возвращает:** str (путь к файлу) или None

#### `async export_to_json(messages, filename='messages.json')`

Экспорт в JSON.

**Параметры:**
- `messages` (List[Dict]): Список сообщений
- `filename` (str): Имя файла

#### `async export_to_csv(messages, filename='messages.csv')`

Экспорт в CSV.

**Параметры:**
- `messages` (List[Dict]): Список сообщений
- `filename` (str): Имя файла

#### `async search_messages(channel_username, query, limit=None)`

Поиск сообщений.

**Параметры:**
- `channel_username` (str): Имя канала
- `query` (str): Поисковый запрос
- `limit` (int, optional): Максимальное количество результатов

**Возвращает:** List[Dict] с найденными сообщениями

#### `async get_channel_participants(channel_username, limit=None)`

Получение участников канала.

**Параметры:**
- `channel_username` (str): Имя канала
- `limit` (int, optional): Максимальное количество участников

**Возвращает:** List[Dict] со списком участников

## ❓ Часто задаваемые вопросы

### Как парсить приватные каналы?

Для приватных каналов вы должны быть подписаны на них. Используйте такой же синтаксис:

```python
messages = await parser.parse_messages('https://t.me/joinchat/XXXXXXXXXX')
```

### Можно ли парсить каналы без номера телефона?

Нет, Telethon требует авторизации через номер телефона. Это требование Telegram API.

### Сколько сообщений можно спарсить?

Нет жестких ограничений, но Telegram может применить флуд-контроль при слишком частых запросах. Рекомендуется добавлять небольшие задержки между большими запросами.

### Как избежать бана?

1. Не отправляйте слишком много запросов слишком быстро
2. Используйте разумные лимиты (не более 500-1000 сообщений за раз)
3. Добавляйте задержки между запросами (asyncio.sleep)
4. Не используйте парсер для спама или нарушения правил Telegram

### Можно ли использовать бот-токен вместо номера телефона?

Можно, но боты имеют ограниченный доступ к API. Многие функции не будут работать с ботами.

### Файл сессии безопасен?

Файл сессии содержит ваши учетные данные. Храните его в безопасном месте и не публикуйте. Добавьте `*.session` в `.gitignore`.

## 🔧 Устранение неполадок

### Ошибка "SessionPasswordNeededError"

**Проблема:** У вас включена двухфакторная аутентификация.

**Решение:** Введите пароль при запросе.

### Ошибка "FloodWaitError"

**Проблема:** Вы отправили слишком много запросов.

**Решение:** Подождите указанное время или добавьте задержки:

```python
import asyncio
await asyncio.sleep(5)  # Пауза 5 секунд
```

### Ошибка "ChannelPrivateError"

**Проблема:** Канал приватный и вы не подписаны на него.

**Решение:** Подпишитесь на канал через Telegram.

### Ошибка "UsernameNotOccupiedError"

**Проблема:** Канал с таким именем не существует.

**Решение:** Проверьте правильность имени канала.

### Медиа файлы не скачиваются

**Проблема:** Недостаточно прав или файл удален.

**Решение:** Убедитесь что:
1. Сообщение содержит медиа
2. У вас есть доступ к каналу
3. Директория для сохранения существует и доступна для записи

## 📝 Структура данных сообщения

Каждое сообщение представлено словарем со следующими полями:

```python
{
    'id': 12345,                          # ID сообщения
    'date': '2025-12-03T10:30:00',        # Дата публикации
    'text': 'Текст сообщения',            # Текст
    'views': 1000,                        # Количество просмотров
    'forwards': 50,                       # Количество репостов
    'replies': 10,                        # Количество ответов
    'edit_date': '2025-12-03T11:00:00',  # Дата редактирования (если есть)
    'from_id': 123456789,                 # ID отправителя
    'grouped_id': None,                   # ID группы (для альбомов)
    'media_type': 'photo',                # Тип медиа
    'mime_type': 'image/jpeg',            # MIME тип (для документов)
    'has_buttons': True,                  # Есть ли кнопки
    'buttons_count': 2                    # Количество кнопок
}
```

## 🛡️ Безопасность

1. **Не публикуйте API ключи** - храните их в переменных окружения или конфигурационных файлах
2. **Не публикуйте файлы сессий** - добавьте `*.session` в `.gitignore`
3. **Используйте виртуальное окружение** - изолируйте зависимости проекта
4. **Соблюдайте правила Telegram** - не используйте для спама или злоупотреблений

## 📄 Создание .gitignore

Создайте файл `.gitignore` в корне проекта:

```gitignore
# Файлы сессий Telegram
*.session
*.session-journal

# Виртуальное окружение
venv/
env/
ENV/

# Скачанные файлы
downloads/
photos/
videos/

# Конфигурация
config.py
.env

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python

# IDE
.vscode/
.idea/
*.swp
*.swo

# Данные
*.json
*.csv
*.db
```

## 🌟 Рекомендации по использованию

1. **Для больших каналов** используйте лимиты и фильтры
2. **Сохраняйте прогресс** регулярно экспортируя данные
3. **Используйте try-except** для обработки ошибок в production коде
4. **Добавляйте логирование** для отслеживания процесса парсинга
5. **Тестируйте на небольших датасетах** перед полным парсингом

## 📞 Поддержка

Если у вас возникли проблемы:

1. Проверьте [FAQ](#часто-задаваемые-вопросы)
2. Изучите [Устранение неполадок](#устранение-неполадок)
3. Посмотрите [официальную документацию Telethon](https://docs.telethon.dev)
4. Проверьте issues в репозитории

## 📚 Дополнительные ресурсы

- [Официальная документация Telethon](https://docs.telethon.dev)
- [Telegram API Documentation](https://core.telegram.org/api)
- [Telethon на GitHub](https://github.com/LonamiWebs/Telethon)
- [Примеры кода Telethon](https://docs.telethon.dev/en/stable/examples/)

## ⚖️ Лицензия

Этот проект создан в образовательных целях. Используйте на свой страх и риск. Автор не несет ответственности за неправомерное использование.

При использовании парсера соблюдайте:
- [Условия использования Telegram](https://telegram.org/tos)
- Местное законодательство о защите данных
- Политику конфиденциальности

## 🎓 Заключение

Этот парсер предоставляет мощные инструменты для работы с Telegram каналами. Используйте его ответственно и этично.

**Удачного парсинга! 🚀**

---

*Последнее обновление: Декабрь 2025*

