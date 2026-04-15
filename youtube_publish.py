"""
Публикация метаданных видео на YouTube.

Использование:
  python3 youtube_publish.py --video-id VIDEO_ID --package results/1video-package.md

Скрипт читает готовый пакет из файла и применяет к видео:
  - заголовок
  - описание (с тайм-кодами и хэштегами)
  - теги
  - превью (если есть файл thumbnail.jpg рядом с пакетом)
"""

import argparse
import os
import re
import sys
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Добавляем путь к модулю авторизации
sys.path.insert(0, os.path.dirname(__file__))
from youtube_auth import get_credentials


def parse_package(package_path: str) -> dict:
    """Извлекает заголовок, описание и теги из markdown-пакета."""
    with open(package_path, encoding="utf-8") as f:
        content = f.read()

    result = {}

    # Заголовок — ищем рекомендованный вариант (строка после 🏆 Рекомендую)
    rec_match = re.search(r"🏆 \*\*Рекомендую:\*\* Вариант ([ABC])", content)
    if rec_match:
        variant = rec_match.group(1)
        title_match = re.search(
            rf"Вариант {variant}[^:]*:\*\*\s*\n([^\n_—]+)",
            content
        )
        if title_match:
            result["title"] = title_match.group(1).strip()
    # Fallback — первый вариант A
    if not result.get("title"):
        title_match = re.search(r"Вариант A[^:]*:\*\*\s*\n([^\n_—]+)", content)
        if title_match:
            result["title"] = title_match.group(1).strip()

    # Описание — весь блок между заголовком 2️⃣ и разделителем ---
    desc_match = re.search(
        r"# 2️⃣ SEO-ОПИСАНИЕ[^\n]*\n\n(.*?)\n\n---\n",
        content, re.DOTALL
    )
    if desc_match:
        # Убираем строки **Символов:** и **Главный запрос:**
        desc = desc_match.group(1).strip()
        desc = re.sub(r"\n\*\*Символов:.*", "", desc, flags=re.DOTALL)
        result["description"] = desc.strip()

    # Теги — строка после **ТЕГИ:**
    tags_match = re.search(r"\*\*ТЕГИ:\*\*\s*\n([^\n#]+(?:\n[^\n#*]+)*)", content)
    if tags_match:
        tags_raw = tags_match.group(1).strip()
        result["tags"] = [t.strip().lstrip("#") for t in re.split(r"[,\n]+", tags_raw) if t.strip()]

    return result


def update_video(youtube, video_id: str, title: str, description: str, tags: list, make_public: bool = False):
    """Обновляет метаданные видео."""
    parts = ["snippet"]
    body = {
        "id": video_id,
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "27",  # Education
        }
    }
    if make_public:
        parts.append("status")
        body["status"] = {"privacyStatus": "public"}

    response = youtube.videos().update(
        part=",".join(parts),
        body=body
    ).execute()
    if make_public:
        print(f"✅ Видео открыто публично")
    print(f"✅ Метаданные обновлены: https://youtu.be/{response['id']}")
    return response


def upload_thumbnail(youtube, video_id: str, thumbnail_path: str):
    """Загружает превью."""
    media = MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
    youtube.thumbnails().set(
        videoId=video_id,
        media_body=media
    ).execute()
    print(f"✅ Превью загружено")


def main():
    parser = argparse.ArgumentParser(description="Публикация метаданных видео на YouTube")
    parser.add_argument("--video-id", required=True, help="ID видео на YouTube (из URL)")
    parser.add_argument("--package", required=True, help="Путь к markdown-пакету")
    parser.add_argument("--thumbnail", help="Путь к файлу превью (JPG/PNG)")
    parser.add_argument("--make-public", action="store_true", help="Сделать видео публичным")
    parser.add_argument("--dry-run", action="store_true", help="Показать что будет загружено, без отправки")
    args = parser.parse_args()

    if not os.path.exists(args.package):
        print(f"❌ Файл пакета не найден: {args.package}")
        sys.exit(1)

    print(f"📄 Читаю пакет: {args.package}")
    data = parse_package(args.package)

    if not data.get("title"):
        print("❌ Не удалось извлечь заголовок из пакета. Проверьте формат файла.")
        sys.exit(1)

    print(f"\n📋 Что будет загружено:")
    print(f"   Заголовок: {data.get('title', '—')}")
    print(f"   Описание:  {len(data.get('description', ''))} символов")
    print(f"   Теги:      {', '.join(data.get('tags', []))}")
    if args.thumbnail:
        print(f"   Превью:    {args.thumbnail}")
    if args.make_public:
        print(f"   Доступ:    публичное")

    if args.dry_run:
        print("\n⚠️  Dry-run режим — ничего не загружено")
        return

    print(f"\n🔐 Авторизация...")
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    update_video(
        youtube,
        video_id=args.video_id,
        title=data["title"],
        description=data.get("description", ""),
        tags=data.get("tags", []),
        make_public=args.make_public,
    )

    if args.thumbnail and os.path.exists(args.thumbnail):
        upload_thumbnail(youtube, args.video_id, args.thumbnail)
    elif args.thumbnail:
        print(f"⚠️  Файл превью не найден: {args.thumbnail}")

    print(f"\n✅ Готово! Видео: https://youtu.be/{args.video_id}")


if __name__ == "__main__":
    main()
