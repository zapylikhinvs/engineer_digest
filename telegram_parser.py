"""
Парсер Telegram каналов с использованием библиотеки Telethon
Автор: Telegram Parser
Дата: 2025
"""

import asyncio
import json
import csv
import logging
import re
from datetime import datetime, timezone
from typing import Optional, List, Dict
from telethon import TelegramClient, events
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument, MessageMediaWebPage
from telethon.errors import SessionPasswordNeededError, FloodWaitError, ChannelPrivateError
import os
from typing import Union

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('telegram_parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TelegramChannelParser:
    """
    Класс для парсинга сообщений из Telegram каналов
    """
    
    def __init__(self, api_id: int, api_hash: str, phone: str, session_name: str = 'parser_session'):
        """
        Инициализация парсера
        
        Args:
            api_id: API ID из my.telegram.org
            api_hash: API Hash из my.telegram.org
            phone: Номер телефона для авторизации
            session_name: Имя файла сессии
        """
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone = phone
        self.session_name = session_name
        self.client = TelegramClient(session_name, api_id, api_hash)
        logger.info(f"Инициализация парсера с сессией: {session_name}")
        
    async def start(self):
        """Запуск клиента и авторизация"""
        try:
            await self.client.start(phone=self.phone)
            logger.info("✓ Клиент успешно запущен и авторизован")
            print("✓ Клиент успешно запущен и авторизован")
        except Exception as e:
            logger.error(f"Ошибка при запуске клиента: {e}")
            raise
        
    async def stop(self):
        """Остановка клиента"""
        try:
            await self.client.disconnect()
            logger.info("✓ Клиент отключен")
            print("✓ Клиент отключен")
        except Exception as e:
            logger.error(f"Ошибка при отключении клиента: {e}")
        
    async def get_channel_info(self, channel_username: str) -> Dict:
        """
        Получение информации о канале
        
        Args:
            channel_username: Имя канала (с @ или без)
            
        Returns:
            Dict с информацией о канале
        """
        try:
            logger.info(f"Получение информации о канале: {channel_username}")
            entity = await self.client.get_entity(channel_username)
            
            info = {
                'id': entity.id,
                'title': entity.title,
                'username': entity.username if hasattr(entity, 'username') else None,
                'participants_count': entity.participants_count if hasattr(entity, 'participants_count') else None,
                'about': entity.about if hasattr(entity, 'about') else None,
                'created': entity.date.isoformat() if hasattr(entity, 'date') else None,
            }
            
            logger.info(f"✓ Информация о канале '{info['title']}' получена")
            print(f"✓ Информация о канале '{info['title']}' получена")
            return info
            
        except Exception as e:
            logger.error(f"Ошибка при получении информации о канале {channel_username}: {e}")
            print(f"✗ Ошибка при получении информации о канале: {e}")
            return {}
    
    def _normalize_source(self, source: Union[str, int]) -> tuple:
        """Normalize channel/chat source to (entity_arg, clean_name) tuple."""
        if isinstance(source, int):
            return source, str(source).replace('-', '')
        s = str(source).strip()
        if s.lstrip('-').isdigit():
            return int(s), s.replace('-', '')
        return s, s.replace('@', '')

    def extract_links(self, text: str) -> List[str]:
        """
        Извлечение всех ссылок из текста
        
        Args:
            text: Текст сообщения
            
        Returns:
            Список найденных ссылок
        """
        if not text:
            return []
        
        # Регулярное выражение для поиска URL
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        links = re.findall(url_pattern, text)
        return links
    
    async def download_media_file(self, message, message_id: int, channel_clean: str, media_type: str, index: int = 1) -> Optional[str]:
        """
        Скачивание медиа файла из сообщения
        
        Args:
            message: Объект сообщения
            message_id: ID сообщения
            channel_clean: Имя канала без @
            media_type: Тип медиа (video, photo, document)
            index: Порядковый номер файла (для групп)
            
        Returns:
            Путь к скачанному файлу или None
        """
        try:
            # Создаем директорию для типа медиа
            media_dir = f'downloads/{media_type}s/'
            os.makedirs(media_dir, exist_ok=True)
            
            # Определяем расширение файла
            extension = ''
            if hasattr(message.media, 'document') and message.media.document.mime_type:
                mime_type = message.media.document.mime_type
                if 'video' in mime_type:
                    extension = '.mp4'
                elif 'jpeg' in mime_type or 'jpg' in mime_type:
                    extension = '.jpg'
                elif 'png' in mime_type:
                    extension = '.png'
                elif 'gif' in mime_type:
                    extension = '.gif'
                else:
                    # Для документов пытаемся получить расширение из атрибутов
                    for attr in message.media.document.attributes:
                        if hasattr(attr, 'file_name') and attr.file_name:
                            extension = os.path.splitext(attr.file_name)[1]
                            break
                    if not extension:
                        extension = '.bin'
            elif isinstance(message.media, MessageMediaPhoto):
                extension = '.jpg'
            
            # Формируем имя файла: id_channelname_index
            filename = f"{message_id}_{channel_clean}_{index}{extension}"
            file_path = os.path.join(media_dir, filename)
            
            # Скачиваем файл
            downloaded_path = await self.client.download_media(message, file_path)
            
            if downloaded_path:
                logger.info(f"✓ Скачан {media_type}: {filename}")
                return downloaded_path
            else:
                logger.warning(f"Не удалось скачать {media_type} из сообщения {message_id}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка при скачивании медиа из сообщения {message_id}: {e}")
            return None
    
    def merge_grouped_messages(self, messages: List[Dict]) -> List[Dict]:
        """
        Объединяет сообщения из медиа-групп (альбомов) в один пост
        
        Args:
            messages: Список сообщений
            
        Returns:
            Список с объединенными сообщениями
        """
        grouped = {}
        result = []
        
        for msg in messages:
            group_id = msg.get('grouped_id')
            
            if group_id:
                # Это часть группы
                if group_id not in grouped:
                    grouped[group_id] = {
                        'messages': [msg],
                        'main_msg': msg
                    }
                else:
                    grouped[group_id]['messages'].append(msg)
                    # Выбираем сообщение с текстом как основное
                    if msg.get('content') and not grouped[group_id]['main_msg'].get('content'):
                        grouped[group_id]['main_msg'] = msg
            else:
                # Обычное сообщение без группы
                result.append(msg)
        
        # Обрабатываем группы
        for group_id, group_data in grouped.items():
            msgs = group_data['messages']
            main_msg = group_data['main_msg'].copy()
            
            # Собираем все медиа со счетчиками
            all_videos = []
            all_images = []
            all_docs = []
            all_links = []
            
            for msg in msgs:
                all_videos.extend(msg.get('video_link', []))
                all_images.extend(msg.get('img_link', []))
                all_docs.extend(msg.get('doc_link', []))
                all_links.extend(msg.get('link', []))
            
            # Переименовываем файлы с правильными индексами
            main_msg['video_link'] = self._renumber_media_files(all_videos, main_msg['id'], main_msg['author'].replace('@', ''), 'video')
            main_msg['img_link'] = self._renumber_media_files(all_images, main_msg['id'], main_msg['author'].replace('@', ''), 'photo')
            main_msg['doc_link'] = self._renumber_media_files(all_docs, main_msg['id'], main_msg['author'].replace('@', ''), 'document')
            main_msg['link'] = list(set(all_links))  # Убираем дубликаты
            
            # Берем максимальные значения
            main_msg['views'] = max(msg['views'] for msg in msgs)
            main_msg['retweets'] = max(msg['retweets'] for msg in msgs)
            main_msg['replies'] = max(msg['replies'] for msg in msgs)
            
            result.append(main_msg)
        
        # Сортируем по ID в обратном порядке
        result.sort(key=lambda x: x['id'], reverse=True)
        
        if grouped:
            logger.info(f"Объединено медиа-групп: {len(grouped)}, итого сообщений: {len(result)}")
        
        return result
    
    def _renumber_media_files(self, file_paths: List[str], msg_id: int, channel: str, media_type: str) -> List[str]:
        """
        Переименовывает медиа файлы с правильной нумерацией
        
        Args:
            file_paths: Список путей к файлам
            msg_id: ID сообщения
            channel: Имя канала без @
            media_type: Тип медиа
            
        Returns:
            Список путей с переименованными файлами
        """
        if not file_paths:
            return []
        
        new_paths = []
        for i, old_path in enumerate(file_paths, 1):
            if os.path.exists(old_path):
                # Получаем расширение
                _, ext = os.path.splitext(old_path)
                # Новое имя файла
                new_filename = f"{msg_id}_{channel}_{i}{ext}"
                new_path = os.path.join(f'downloads/{media_type}s/', new_filename)
                
                try:
                    # Переименовываем файл
                    os.rename(old_path, new_path)
                    new_paths.append(new_path)
                    logger.debug(f"Переименован: {old_path} → {new_path}")
                except Exception as e:
                    logger.error(f"Ошибка при переименовании {old_path}: {e}")
                    new_paths.append(old_path)
            else:
                new_paths.append(old_path)
        
        return new_paths
    
    async def parse_messages_by_date_range(self,
                                          channel_username: str,
                                          start_date: datetime,
                                          end_date: datetime,
                                          limit: Optional[int] = None,
                                          download_media: bool = True) -> List[Dict]:
        """
        Парсинг сообщений за определенный период времени с новой структурой
        
        Args:
            channel_username: Имя канала (с @ или без)
            start_date: Начальная дата (включительно)
            end_date: Конечная дата (включительно)
            limit: Максимальное количество сообщений (опционально)
            download_media: Скачивать ли медиа файлы
            
        Returns:
            List[Dict] со списком сообщений за указанный период
        """
        messages_data = []
        
        try:
            logger.info(f"Парсинг {channel_username} с {start_date.date()} по {end_date.date()}")
            entity_arg, channel_clean = self._normalize_source(channel_username)
            entity = await self.client.get_entity(entity_arg)

            # Получаем информацию о канале
            channel_title = entity.title if hasattr(entity, 'title') else str(channel_username)
            channel_description = entity.about if hasattr(entity, 'about') else ''
            channel_info = f"{channel_title} | {channel_description}"
            
            logger.info(f"✓ Канал найден: '{channel_title}'")
            print(f"✓ Парсинг канала '{channel_title}' с {start_date.date()} по {end_date.date()}")
            
            message_count = 0
            filtered_count = 0
            
            # Преобразуем даты в timezone-aware (UTC) для корректного сравнения
            start_date_aware = start_date.replace(tzinfo=timezone.utc) if start_date.tzinfo is None else start_date
            end_date_aware = end_date.replace(tzinfo=timezone.utc) if end_date.tzinfo is None else end_date
            
            # Начинаем с конечной даты (более новой)
            async for message in self.client.iter_messages(
                entity,
                offset_date=end_date_aware,
                limit=limit
            ):
                message_count += 1
                
                # Если сообщение старше начальной даты - останавливаем
                if message.date < start_date_aware:
                    logger.info(f"Достигнута начальная дата, обработано {message_count} сообщений")
                    break
                
                filtered_count += 1
                
                # Извлечение ссылок из текста
                links = self.extract_links(message.text) if message.text else []
                
                # Обработка медиа
                is_media = 0
                video_links = []
                img_links = []
                doc_links = []
                
                # Проверяем, есть ли реальное медиа (не web preview)
                has_real_media = False
                if message.media:
                    # MessageMediaWebPage - это просто превью ссылки, не считается медиа
                    if not isinstance(message.media, MessageMediaWebPage):
                        has_real_media = True
                        is_media = 1
                
                # ====== СБОР РЕАКЦИЙ ======
                reactions_total = 0
                reactions_detail = {}
                if hasattr(message, 'reactions') and message.reactions and hasattr(message.reactions, 'results'):
                    for reaction in message.reactions.results:
                        key = str(getattr(reaction, 'reaction', ''))
                        reactions_detail[key] = reaction.count
                        reactions_total += reaction.count

                if has_real_media:
                    # Обработка фотографий
                    if isinstance(message.media, MessageMediaPhoto):
                        if download_media:
                            photo_path = await self.download_media_file(message, message.id, channel_clean, 'photo', 1)
                            if photo_path:
                                img_links.append(photo_path)
                        else:
                            img_links.append(f"https://t.me/{channel_clean}/{message.id}")
                    
                    # Обработка документов (видео, файлы и т.д.)
                    elif isinstance(message.media, MessageMediaDocument):
                        mime_type = message.media.document.mime_type if message.media.document.mime_type else ''
                        
                        # Видео
                        if 'video' in mime_type:
                            if download_media:
                                video_path = await self.download_media_file(message, message.id, channel_clean, 'video', 1)
                                if video_path:
                                    video_links.append(video_path)
                            else:
                                video_links.append(f"https://t.me/{channel_clean}/{message.id}")
                        
                        # Изображения в формате документа
                        elif 'image' in mime_type:
                            if download_media:
                                img_path = await self.download_media_file(message, message.id, channel_clean, 'photo', 1)
                                if img_path:
                                    img_links.append(img_path)
                            else:
                                img_links.append(f"https://t.me/{channel_clean}/{message.id}")
                        
                        # Другие документы
                        else:
                            if download_media:
                                doc_path = await self.download_media_file(message, message.id, channel_clean, 'document', 1)
                                if doc_path:
                                    doc_links.append(doc_path)
                            else:
                                doc_links.append(f"https://t.me/{channel_clean}/{message.id}")
                
                # Новая структура данных
                msg_data = {
                    'id': message.id,
                    'author': str(channel_username),
                    'info': channel_info,
                    'content': message.text if message.text else '',
                    'posted_at': message.date.isoformat(),
                    'views': message.views if message.views else 0,
                    'retweets': message.forwards if message.forwards else 0,
                    'replies': message.replies.replies if message.replies else 0,
                    'источник': 'тг',
                    'is_media': is_media,
                    'grouped_id': message.grouped_id,
                    'video_link': video_links if video_links else [],
                    'img_link': img_links if img_links else [],
                    'doc_link': doc_links if doc_links else [],
                    'link': links if links else [],
                    # Новые поля:
                    'reactions_total': reactions_total,
                    'reactions': reactions_detail if reactions_detail else {},
                }
                
                messages_data.append(msg_data)
                
                if message_count % 50 == 0:
                    logger.info(f"  Обработано {message_count} сообщений, отфильтровано {filtered_count}")
                    print(f"  Обработано сообщений: {message_count}, в период попало: {filtered_count}")
            
            logger.info(f"✓ Парсинг {channel_username} завершен: {len(messages_data)} сообщений за период")
            
            # Объединяем сгруппированные сообщения (медиа-альбомы)
            if messages_data:
                original_count = len(messages_data)
                messages_data = self.merge_grouped_messages(messages_data)
                if len(messages_data) < original_count:
                    logger.info(f"  Объединено медиа-групп: {original_count} → {len(messages_data)} сообщений")
                    print(f"  Объединено медиа-альбомов: {original_count} → {len(messages_data)}")
            
            print(f"✓ Получено {len(messages_data)} сообщений за указанный период")
            return messages_data
            
        except FloodWaitError as e:
            logger.warning(f"FloodWaitError: ждем {e.seconds} секунд")
            print(f"⚠ Нужно подождать {e.seconds} секунд...")
            await asyncio.sleep(e.seconds)
            return await self.parse_messages_by_date_range(channel_username, start_date, end_date, limit, download_media)
        except ChannelPrivateError:
            logger.error(f"Канал {channel_username} приватный или недоступен")
            print(f"✗ Канал {channel_username} приватный или недоступен")
            return messages_data
        except Exception as e:
            logger.error(f"Ошибка при парсинге {channel_username}: {e}", exc_info=True)
            print(f"✗ Ошибка: {e}")
            return messages_data
    
    
    async def parse_multiple_channels_by_date(self,
                                            channels: List[str],
                                            start_date: datetime,
                                            end_date: datetime,
                                            limit: Optional[int] = None,
                                            download_media: bool = True) -> List[Dict]:
        """
        Парсинг нескольких каналов за определенный период
        
        Args:
            channels: Список каналов
            start_date: Начальная дата
            end_date: Конечная дата
            limit: Лимит сообщений с каждого канала
            download_media: Скачивать ли медиа файлы
            
        Returns:
            List[Dict] всех сообщений
        """
        all_messages = []
        
        logger.info(f"Парсинг {len(channels)} каналов с {start_date.date()} по {end_date.date()}")
        print(f"\n{'='*60}")
        print(f"Парсинг {len(channels)} каналов")
        print(f"Период: с {start_date.date()} по {end_date.date()}")
        print(f"Скачивание медиа: {'Да' if download_media else 'Нет'}")
        print(f"{'='*60}\n")
        
        for i, channel in enumerate(channels, 1):
            try:
                logger.info(f"[{i}/{len(channels)}] Парсинг {channel}")
                print(f"[{i}/{len(channels)}] {channel}")
                
                messages = await self.parse_messages_by_date_range(
                    channel, start_date, end_date, limit, download_media
                )
                all_messages.extend(messages)
                
                logger.info(f"✓ Получено {len(messages)} сообщений")
                print(f"✓ Получено {len(messages)} сообщений\n")
                
                # Пауза между каналами
                if i < len(channels):
                    await asyncio.sleep(2)
                    
            except Exception as e:
                logger.error(f"Ошибка {channel}: {e}", exc_info=True)
                print(f"✗ Ошибка: {e}\n")
                continue
        
        logger.info(f"✓ Всего сообщений: {len(all_messages)}")
        print(f"\n{'='*60}")
        print(f"✓ Парсинг завершен!")
        print(f"  Всего сообщений: {len(all_messages)}")
        print(f"  Каналов обработано: {len(set(m['author'] for m in all_messages))}")
        print(f"{'='*60}\n")
        
        return all_messages
    
    async def export_to_json(self, messages: List[Dict], filename: str = 'messages.json'):
        """
        Экспорт сообщений в JSON файл
        
        Args:
            messages: Список сообщений
            filename: Имя файла
        """
        try:
            logger.info(f"Экспорт {len(messages)} сообщений в {filename}")
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2)
            logger.info(f"✓ Данные успешно экспортированы в {filename}")
            print(f"✓ Данные экспортированы в {filename}")
        except Exception as e:
            logger.error(f"Ошибка при экспорте в JSON: {e}", exc_info=True)
            print(f"✗ Ошибка при экспорте в JSON: {e}")
    
    async def export_to_csv(self, messages: List[Dict], filename: str = 'messages.csv'):
        """
        Экспорт сообщений в CSV файл с новой структурой
        
        Args:
            messages: Список сообщений
            filename: Имя файла
        """
        try:
            if not messages:
                logger.warning("Нет сообщений для экспорта в CSV")
                print("✗ Нет сообщений для экспорта")
                return
            
            logger.info(f"Экспорт {len(messages)} сообщений в {filename}")
            
            # Определяем все возможные поля с новой структурой
            keys = ['id', 'author', 'info', 'content', 'posted_at', 'views', 'retweets', 
                   'replies', 'источник', 'is_media', 'grouped_id', 'video_link', 'img_link', 'doc_link', 'link']
            
            with open(filename, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                
                for msg in messages:
                    # Преобразуем списки в строки для CSV
                    row = msg.copy()
                    if isinstance(row.get('video_link'), list):
                        row['video_link'] = ', '.join(row['video_link']) if row['video_link'] else ''
                    if isinstance(row.get('img_link'), list):
                        row['img_link'] = ', '.join(row['img_link']) if row['img_link'] else ''
                    if isinstance(row.get('doc_link'), list):
                        row['doc_link'] = ', '.join(row['doc_link']) if row['doc_link'] else ''
                    if isinstance(row.get('link'), list):
                        row['link'] = ', '.join(row['link']) if row['link'] else ''
                    if isinstance(row.get('reactions'), dict):
                        row['reactions'] = ', '.join([f"{k}:{v}" for k, v in row['reactions'].items()])
                    writer.writerow(row)
            
            logger.info(f"✓ Данные успешно экспортированы в {filename}")
            print(f"✓ Данные экспортированы в {filename}")
        except Exception as e:
            logger.error(f"Ошибка при экспорте в CSV: {e}", exc_info=True)
            print(f"✗ Ошибка при экспорте в CSV: {e}")
    


if __name__ == '__main__':
    print("Run via: python scripts/run_parser.py --start YYYY-MM-DD --end YYYY-MM-DD")

