"""
Обёртка над TelegramChannelParser: читает .env и channels.txt,
парсит за указанный период и сохраняет в JSON.

Использование:
    python scripts/run_parser.py --start 2026-05-04 --end 2026-05-11
    python scripts/run_parser.py --days 7   # последние 7 дней
"""
import argparse
import asyncio
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from telegram_parser import TelegramChannelParser  # noqa: E402


def read_channels(path: Path) -> list:
    sources = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        sources.append(line)
    return sources


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--start', help='YYYY-MM-DD')
    p.add_argument('--end', help='YYYY-MM-DD')
    p.add_argument('--days', type=int, help='last N days (overrides start/end)')
    p.add_argument('--channels', default=str(PROJECT_ROOT / 'channels.txt'))
    p.add_argument('--out-dir', default=str(PROJECT_ROOT))
    p.add_argument('--limit', type=int, default=None)
    return p.parse_args()


async def amain():
    args = parse_args()
    load_dotenv(PROJECT_ROOT / '.env')

    api_id = int(os.environ['TELEGRAM_API_ID'])
    api_hash = os.environ['TELEGRAM_API_HASH']
    phone = os.environ['TELEGRAM_PHONE']

    if args.days:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=args.days)
    else:
        if not (args.start and args.end):
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)
        else:
            start_date = datetime.strptime(args.start, '%Y-%m-%d')
            end_date = datetime.strptime(args.end, '%Y-%m-%d')

    channels = read_channels(Path(args.channels))
    if not channels:
        print(f'No channels in {args.channels}')
        sys.exit(1)

    print(f'Channels: {len(channels)} | Period: {start_date.date()} → {end_date.date()}')

    parser = TelegramChannelParser(api_id, api_hash, phone,
                                   session_name=str(PROJECT_ROOT / 'parser_session'))
    await parser.start()
    try:
        all_messages = await parser.parse_multiple_channels_by_date(
            channels, start_date, end_date,
            limit=args.limit, download_media=False,
        )
    finally:
        await parser.stop()

    date_str = f"{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
    out_json = Path(args.out_dir) / f'channels_{date_str}.json'
    await parser.export_to_json(all_messages, str(out_json))
    print(f'OK: {len(all_messages)} messages → {out_json}')
    print(out_json)


if __name__ == '__main__':
    asyncio.run(amain())
