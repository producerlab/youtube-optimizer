"""
Скачивает субтитры с YouTube и конвертирует в транскрибацию.

Использование:
  python3 youtube_transcribe.py https://youtu.be/VIDEO_ID
  python3 youtube_transcribe.py https://www.youtube.com/watch?v=VIDEO_ID
"""

import os
import re
import sys
import glob
import subprocess
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TRANSCRIPTIONS_DIR = os.path.join(SCRIPT_DIR, "transcriptions")


def download_subtitles(url: str, output_dir: str) -> str:
    """Скачивает субтитры через yt-dlp, возвращает путь к VTT файлу."""
    # Шаблон имени файла
    template = os.path.join(output_dir, "%(title)s")

    cmd = [
        "yt-dlp",
        "--write-auto-subs",
        "--sub-lang", "ru",
        "--skip-download",
        "--output", template,
        url,
    ]

    print(f"⬇️  Скачиваю субтитры: {url}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0 and "has no subtitles" in result.stderr:
        print("⚠️  Русских субтитров нет, пробую английские...")
        cmd[3] = "en"
        result = subprocess.run(cmd, capture_output=True, text=True)

    # Найдём скачанный VTT файл
    vtt_files = sorted(glob.glob(os.path.join(output_dir, "*.vtt")), key=os.path.getmtime)
    if not vtt_files:
        print("STDERR:", result.stderr[-500:])
        raise RuntimeError("Субтитры не скачались. Возможно видео ещё обрабатывается на YouTube (подождите 30-40 минут).")

    return vtt_files[-1]


def vtt_to_text(vtt_path: str) -> str:
    """Конвертирует VTT субтитры в plain text с таймкодами (MM:SS)."""
    with open(vtt_path, encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    result = []
    current_time = None
    current_text = []
    seen_texts = set()

    for line in lines:
        line = line.strip()

        time_match = re.match(r"(\d{2}:\d{2}:\d{2})\.\d+ -->", line)
        if time_match:
            if current_time and current_text:
                text = " ".join(current_text).strip()
                text = re.sub(r"<[^>]+>", "", text)
                text = re.sub(r"\s+", " ", text).strip()

                if text and text not in seen_texts and not text.startswith("Kind:"):
                    parts = current_time.split(":")
                    total_minutes = int(parts[0]) * 60 + int(parts[1])
                    seconds = parts[2]
                    formatted = f"({total_minutes}:{seconds})"
                    result.append(f"{formatted} {text}")
                    seen_texts.add(text)

                current_text = []
            current_time = time_match.group(1)

        elif line and not line.startswith("WEBVTT") and not line.isdigit() and "-->" not in line:
            current_text.append(line)

    return "\n".join(result)


def get_video_title(vtt_path: str) -> str:
    """Извлекает название видео из имени VTT файла."""
    basename = os.path.basename(vtt_path)
    # Убираем .ru.vtt или .en.vtt
    title = re.sub(r"\.[a-z]{2}\.vtt$", "", basename)
    return title


def main():
    if len(sys.argv) < 2:
        print("Использование: python3 youtube_transcribe.py <YouTube URL>")
        sys.exit(1)

    url = sys.argv[1]
    os.makedirs(TRANSCRIPTIONS_DIR, exist_ok=True)

    # Скачиваем субтитры
    vtt_path = download_subtitles(url, TRANSCRIPTIONS_DIR)
    print(f"✅ Субтитры скачаны: {os.path.basename(vtt_path)}")

    # Конвертируем в текст
    title = get_video_title(vtt_path)
    text = vtt_to_text(vtt_path)

    if not text.strip():
        raise RuntimeError("Транскрибация пустая — субтитры не распознаны")

    # Сохраняем
    out_path = os.path.join(TRANSCRIPTIONS_DIR, f"{title}.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)

    # Удаляем VTT файл
    os.remove(vtt_path)

    lines = text.split("\n")
    print(f"✅ Транскрибация готова: {out_path}")
    print(f"   Строк: {len(lines)}")
    print(f"\nПервые 3 строки:")
    print("\n".join(lines[:3]))
    print(f"\n→ Запускайте:")
    print(f"  /youtube-optimizer 0-youtube/transcriptions/{os.path.basename(out_path)}")


if __name__ == "__main__":
    main()
