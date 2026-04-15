"""
Генерация превью через Freepik Mystic API (Nano Banana Pro).

Использование:
  python3 freepik_thumbnail.py --prompt "текст промпта" --output results/thumbnail.png
  python3 freepik_thumbnail.py --package results/package.md --output results/thumbnail.png
"""

import argparse
import base64
import os
import re
import sys
import time
import ssl
import urllib.request
import urllib.parse
import json

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_DIR = os.path.join(SCRIPT_DIR, "credentials")
API_KEY_FILE = os.path.join(CREDENTIALS_DIR, "api freepick")
DEFAULT_SPEAKER = os.path.join(SCRIPT_DIR, "speakers", "roman.png")

API_URL = "https://api.freepik.com/v1/ai/mystic"
SSL_CTX = ssl._create_unverified_context()


def get_api_key() -> str:
    with open(API_KEY_FILE, encoding="utf-8") as f:
        return f.read().strip()


def parse_thumbnail_prompt(package_path: str) -> str:
    with open(package_path, encoding="utf-8") as f:
        content = f.read()
    match = re.search(
        r"ПРОМПТ ДЛЯ MIDJOURNEY.*?```\s*\n(.*?)\n```",
        content, re.DOTALL
    )
    if match:
        return match.group(1).strip()
    return None


def image_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def api_request(url: str, headers: dict, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    for k, v in headers.items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, context=SSL_CTX) as r:
        return json.loads(r.read().decode("utf-8"))


def api_get(url: str, headers: dict) -> dict:
    req = urllib.request.Request(url, method="GET")
    for k, v in headers.items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, context=SSL_CTX) as r:
        return json.loads(r.read().decode("utf-8"))


def generate_thumbnail(prompt: str, output_path: str, speaker_path: str = None) -> str:
    api_key = get_api_key()
    headers = {
        "x-freepik-api-key": api_key,
        "Content-Type": "application/json",
    }

    payload = {
        "prompt": prompt,
        "model": "realism",
        "aspect_ratio": "widescreen_16_9",
        "resolution": "2k",
    }

    # Добавляем фото спикера как style reference
    if speaker_path and os.path.exists(speaker_path):
        print(f"👤 Использую фото спикера: {speaker_path}")
        payload["style_reference"] = image_to_base64(speaker_path)

    print("🎨 Отправляю запрос в Freepik Mystic...")
    result = api_request(API_URL, headers, payload)

    task_id = result.get("task_id") or result.get("data", {}).get("task_id")
    if not task_id:
        raise RuntimeError(f"Нет task_id в ответе: {result}")

    print(f"⏳ Задача создана: {task_id}")

    # Ждём результата
    status_url = f"https://api.freepik.com/v1/ai/mystic/{task_id}"
    for attempt in range(30):
        time.sleep(5)
        status = api_get(status_url, {"x-freepik-api-key": api_key})
        data = status.get("data", status)
        state = data.get("status", "")
        print(f"   Статус: {state} ({attempt+1}/30)")

        if state == "COMPLETED":
            images = data.get("generated", [])
            if not images:
                raise RuntimeError("Нет изображений в ответе")

            # Скачиваем первое изображение
            img_url = images[0]
            print(f"⬇️  Скачиваю: {img_url[:60]}...")
            req = urllib.request.Request(img_url)
            with urllib.request.urlopen(req, context=SSL_CTX) as r:
                img_data = r.read()

            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            if not output_path.endswith((".jpg", ".png")):
                output_path += ".jpg"
            with open(output_path, "wb") as f:
                f.write(img_data)

            size_kb = len(img_data) // 1024
            print(f"✅ Превью сохранено: {output_path} ({size_kb} КБ)")
            return output_path

        elif state == "FAILED":
            raise RuntimeError(f"Генерация не удалась: {data}")

    raise RuntimeError("Таймаут — генерация заняла слишком долго")


def main():
    parser = argparse.ArgumentParser(description="Генерация превью через Freepik Mystic")
    parser.add_argument("--prompt", help="Промпт для генерации")
    parser.add_argument("--package", help="Путь к markdown-пакету")
    parser.add_argument("--speaker", default=DEFAULT_SPEAKER, help="Путь к фото спикера")
    parser.add_argument("--no-speaker", action="store_true", help="Без фото спикера")
    parser.add_argument("--output", default="results/thumbnail.jpg", help="Путь для сохранения")
    args = parser.parse_args()

    if not args.prompt and not args.package:
        print("❌ Укажите --prompt или --package")
        sys.exit(1)

    if args.package:
        if not os.path.exists(args.package):
            print(f"❌ Файл не найден: {args.package}")
            sys.exit(1)
        prompt = parse_thumbnail_prompt(args.package)
        if not prompt:
            print("❌ Не удалось найти промпт в пакете")
            sys.exit(1)
        print(f"📋 Промпт: {prompt[:120]}...")
    else:
        prompt = args.prompt

    speaker = None if args.no_speaker else args.speaker
    output = generate_thumbnail(prompt, args.output, speaker_path=speaker)
    print(f"\n✅ Готово! Откройте: {output}")


if __name__ == "__main__":
    main()
