"""
Публикация поста в Telegram-канал.

Использование:
  python3 telegram_publish.py --text "Текст поста"
  python3 telegram_publish.py --package results/1video-package.md
  python3 telegram_publish.py --package results/1video-package.md --photo results/thumbnail.png
  python3 telegram_publish.py --package results/1video-package.md --dry-run
"""

import argparse
import os
import re
import sys
import ssl
import urllib.request
import urllib.parse
import json

# SSL-проверка отключена (учебный проект, Telegram блокируется в РФ)
SSL_CONTEXT = ssl._create_unverified_context()

CREDENTIALS_DIR = os.path.join(os.path.dirname(__file__), "credentials")
TOKEN_FILE = os.path.join(CREDENTIALS_DIR, "token bot telegram")
CHANNEL_ID = "-1001781256515"

CLUB_PS = "\n\n📌 <b>PS.</b> Хочешь разбираться в маркетплейсах глубже? Вступай в Клуб Титан 👇\nhttps://club.mpbiz.ru/titanclub"


def get_token() -> str:
    with open(TOKEN_FILE, encoding="utf-8") as f:
        return f.read().strip()


def parse_telegram_post(package_path: str) -> str:
    """Извлекает Telegram-пост из markdown-пакета."""
    with open(package_path, encoding="utf-8") as f:
        content = f.read()

    match = re.search(
        r"# 6️⃣ TELEGRAM-ПОСТ\s*\n\n(.*?)\n\n---\nСимволов",
        content, re.DOTALL
    )
    if match:
        return match.group(1).strip()

    # Fallback — всё после заголовка блока 6
    match = re.search(r"# 6️⃣ TELEGRAM-ПОСТ\s*\n\n(.+)", content, re.DOTALL)
    if match:
        text = match.group(1).strip()
        text = re.split(r"\n---\n|\n# ", text)[0].strip()
        return text

    return None


def send_message(token: str, chat_id: str, text: str) -> dict:
    """Отправляет текстовое сообщение."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }).encode("utf-8")

    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")

    with urllib.request.urlopen(req, context=SSL_CONTEXT) as response:
        return json.loads(response.read().decode("utf-8"))


def send_photo(token: str, chat_id: str, photo_path: str, caption: str) -> dict:
    """Отправляет фото с подписью через multipart/form-data."""
    url = f"https://api.telegram.org/bot{token}/sendPhoto"

    boundary = "----TelegramBoundary"
    body = b""

    def field(name, value):
        return (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n"
        ).encode("utf-8")

    body += field("chat_id", chat_id)
    body += field("caption", caption)
    body += field("parse_mode", "HTML")

    with open(photo_path, "rb") as f:
        photo_data = f.read()

    filename = os.path.basename(photo_path)
    body += (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="photo"; filename="{filename}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8")
    body += photo_data
    body += f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

    with urllib.request.urlopen(req, context=SSL_CONTEXT) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Публикация поста в Telegram")
    parser.add_argument("--text", help="Текст поста напрямую")
    parser.add_argument("--package", help="Путь к markdown-пакету (извлечёт блок 6)")
    parser.add_argument("--photo", help="Путь к изображению превью (прикрепить к посту)")
    parser.add_argument("--no-club", action="store_true", help="Не добавлять PS про клуб")
    parser.add_argument("--dry-run", action="store_true", help="Показать текст без отправки")
    args = parser.parse_args()

    if not args.text and not args.package:
        print("❌ Укажите --text или --package")
        sys.exit(1)

    if args.package:
        if not os.path.exists(args.package):
            print(f"❌ Файл не найден: {args.package}")
            sys.exit(1)
        text = parse_telegram_post(args.package)
        if not text:
            print("❌ Не удалось найти Telegram-пост в пакете (блок 6️⃣)")
            sys.exit(1)
    else:
        text = args.text

    # Добавляем PS про клуб
    if not args.no_club:
        text = text + CLUB_PS

    print(f"📋 Текст поста ({len(text)} символов):\n")
    print(text)
    print()

    if args.photo:
        print(f"📸 Фото: {args.photo}")

    if args.dry_run:
        print("⚠️  Dry-run — ничего не отправлено")
        return

    token = get_token()

    if args.photo and os.path.exists(args.photo):
        print("📤 Отправляю фото с подписью...")
        result = send_photo(token, CHANNEL_ID, args.photo, text)
    else:
        if args.photo:
            print(f"⚠️  Фото не найдено: {args.photo}, отправляю текст")
        result = send_message(token, CHANNEL_ID, text)

    if result.get("ok"):
        msg_id = result["result"]["message_id"]
        print(f"✅ Пост опубликован! ID сообщения: {msg_id}")
    else:
        print(f"❌ Ошибка: {result}")
        sys.exit(1)


if __name__ == "__main__":
    main()
