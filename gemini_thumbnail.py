"""
Генерация превью (thumbnail) через Gemini Image API.

Использование:
  python3 gemini_thumbnail.py --prompt "текст промпта" --output results/thumbnail.png
  python3 gemini_thumbnail.py --package results/1video-package.md --output results/thumbnail.png
  python3 gemini_thumbnail.py --package results/1video-package.md --speaker speakers/roman.png --output results/thumbnail.png
"""

import argparse
import os
import re
import sys
import httpx
from google import genai
from google.genai import types

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_DIR = os.path.join(SCRIPT_DIR, "credentials")
API_KEY_FILE = os.path.join(CREDENTIALS_DIR, "api gemini")
DEFAULT_SPEAKER = os.path.join(SCRIPT_DIR, "speakers", "roman.png")

# Размер превью YouTube
THUMBNAIL_WIDTH = 1280
THUMBNAIL_HEIGHT = 720


def get_api_key() -> str:
    with open(API_KEY_FILE, encoding="utf-8") as f:
        return f.read().strip()


def parse_thumbnail_prompt(package_path: str) -> str:
    """Извлекает английский промпт для Gemini из пакета."""
    with open(package_path, encoding="utf-8") as f:
        content = f.read()

    match = re.search(
        r"ПРОМПТ ДЛЯ MIDJOURNEY.*?```\s*\n(.*?)\n```",
        content, re.DOTALL
    )
    if match:
        return match.group(1).strip()

    return None


def load_image_bytes(path: str) -> bytes:
    """Загружает изображение и возвращает байты."""
    with open(path, "rb") as f:
        return f.read()


def generate_thumbnail(prompt: str, output_path: str, speaker_path: str = None) -> str:
    """Генерирует превью через Gemini и сохраняет файл."""
    api_key = get_api_key()
    # SSL отключён (учебный проект, RU-сеть блокирует SSL-хендшейк)
    http_client = httpx.Client(verify=False)
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(httpxClient=http_client),
    )

    # Технические требования
    if speaker_path:
        full_prompt = (
            f"{prompt}\n\n"
            f"IMPORTANT technical requirements:\n"
            f"- YouTube thumbnail, exactly {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT}px, 16:9 ratio\n"
            f"- Place the speaker naturally on the left or right side — do NOT stretch or distort the person\n"
            f"- Keep natural proportions of the speaker's face and body\n"
            f"- Bold readable text on the opposite side from the speaker\n"
            f"- High contrast, professional quality, dark background"
        )
    else:
        full_prompt = (
            f"{prompt}\n\n"
            f"IMPORTANT: YouTube thumbnail, exactly {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT}px, "
            "16:9 aspect ratio. High contrast, bold readable text, professional quality."
        )

    # Формируем содержимое запроса
    contents = []

    if speaker_path and os.path.exists(speaker_path):
        print(f"👤 Использую фото спикера: {speaker_path}")
        speaker_bytes = load_image_bytes(speaker_path)
        # Определяем mime_type по расширению
        ext = os.path.splitext(speaker_path)[1].lower()
        mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
        mime_type = mime_map.get(ext, "image/png")

        contents = [
            types.Part.from_bytes(data=speaker_bytes, mime_type=mime_type),
            types.Part.from_text(text=full_prompt),
        ]
    else:
        contents = [full_prompt]

    print(f"🎨 Генерирую превью через Gemini 3 Pro Image (Nano Banana Pro)...")

    response = client.models.generate_content(
        model="gemini-3-pro-image-preview",
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE", "TEXT"]
        )
    )

    for part in response.candidates[0].content.parts:
        if part.inline_data:
            img_data = part.inline_data.data

            # Сохраняем как PNG
            if not output_path.endswith(".png"):
                output_path = output_path.rsplit(".", 1)[0] + ".png"

            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(img_data)

            size_kb = len(img_data) // 1024
            print(f"✅ Превью сохранено: {output_path} ({size_kb} КБ, {THUMBNAIL_WIDTH}x{THUMBNAIL_HEIGHT})")
            return output_path

        elif part.text:
            print(f"ℹ️  Gemini: {part.text[:200]}")

    raise RuntimeError("Gemini не вернул изображение")


def main():
    parser = argparse.ArgumentParser(description="Генерация превью через Gemini Image")
    parser.add_argument("--prompt", help="Промпт для генерации")
    parser.add_argument("--package", help="Путь к markdown-пакету (извлечёт промпт)")
    parser.add_argument("--speaker", default=DEFAULT_SPEAKER, help="Путь к фото спикера")
    parser.add_argument("--no-speaker", action="store_true", help="Генерировать без фото спикера")
    parser.add_argument("--output", default="results/thumbnail.png", help="Путь для сохранения")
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
            print("❌ Не удалось найти промпт в пакете (блок THUMBNAIL)")
            sys.exit(1)
        print(f"📋 Промпт из пакета: {prompt[:100]}...")
    else:
        prompt = args.prompt

    speaker = None if args.no_speaker else args.speaker

    output = generate_thumbnail(prompt, args.output, speaker_path=speaker)
    print(f"\n✅ Готово! Откройте: {output}")


if __name__ == "__main__":
    main()
