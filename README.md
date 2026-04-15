# YouTube Optimizer — Инструкция по настройке

Инструмент автоматизирует публикацию YouTube-эфиров: генерирует заголовки, описание, тайм-коды, теги, превью и пост в Telegram.

---

## Что нужно настроить

Все токены и ключи хранятся в папке `0-youtube/credentials/` — она не попадает в git.

### 1. YouTube Data API

Нужен для: обновления заголовка, описания, тегов и превью видео, а также открытия доступа.

**Шаги:**

1. Открой [Google Cloud Console](https://console.cloud.google.com/) → создай новый проект
2. Включи YouTube Data API v3:
   - APIs & Services → Library → найди **YouTube Data API v3** → Enable
3. Создай OAuth-приложение:
   - APIs & Services → Credentials → Create Credentials → **OAuth client ID** → Desktop app
   - Скачай JSON-файл
4. Положи скачанный файл в папку:
   ```
   0-youtube/credentials/client_secret_XXXXX.json
   ```
5. Добавь свой Google-аккаунт в тестовые пользователи:
   - Google Auth Platform → Audience → Test users → **+ Add users**
6. При первом запуске `youtube_publish.py` откроется браузер для авторизации — токен сохранится автоматически в `credentials/token.json`

---

### 2. Gemini API (Nano Banana Pro)

Нужен для: генерации превью 1280×720 с фото спикера.

> Требует платный тариф — бесплатный план не поддерживает генерацию изображений.

**Шаги:**

1. Открой [Google AI Studio](https://aistudio.google.com/apikey)
2. Нажми **Create API Key** → выбери проект с подключённым биллингом в Google Cloud
3. Скопируй ключ и сохрани в файл:
   ```
   0-youtube/credentials/api gemini
   ```
   Просто текстовый файл с ключом, без расширения.

---

### 3. Telegram-бот

Нужен для: публикации поста с превью в канал.

**Шаги:**

1. Открой Telegram → найди [@BotFather](https://t.me/BotFather)
2. Отправь `/newbot` → задай имя и username бота
3. Скопируй токен и сохрани в файл:
   ```
   0-youtube/credentials/token bot telegram
   ```
4. Добавь бота в свой канал как администратора с правом **Публикация сообщений**
5. Узнай ID канала через [@username_to_id_bot](https://t.me/username_to_id_bot)
6. Открой `telegram_publish.py` и замени:
   ```python
   CHANNEL_ID = "-1001XXXXXXXXXX"  # вставь свой ID канала
   ```
7. Там же замени ссылку на клуб/сайт в переменной `CLUB_PS`

---

### 4. Фото спикера

Положи фото в папку:
```
0-youtube/speakers/имя.png
```

По умолчанию скрипт использует `speakers/roman.png`. Чтобы поменять — открой `gemini_thumbnail.py` и измени `DEFAULT_SPEAKER`.

---

## Структура папки credentials/

После настройки папка должна выглядеть так:

```
0-youtube/credentials/
├── client_secret_XXXXX.json     # YouTube OAuth
├── token.json                   # создаётся автоматически при первой авторизации
├── api gemini                   # Gemini API key
└── token bot telegram           # Telegram bot token
```

---

## Использование

### Через Claude Code (рекомендуется)

```
/youtube-optimizer https://youtube.com/watch?v=VIDEO_ID
```

Скилл сам скачает транскрибацию, сгенерирует контент, превью и опубликует всё.

### Напрямую через скрипты

```bash
# Скачать транскрибацию
python3 youtube_transcribe.py https://youtube.com/watch?v=VIDEO_ID

# Сгенерировать превью
python3 gemini_thumbnail.py --package results/package.md --output results/thumbnail.png

# Опубликовать на YouTube (метаданные + превью + сделать публичным)
python3 youtube_publish.py --video-id VIDEO_ID --package results/package.md --thumbnail results/thumbnail.png --make-public

# Опубликовать в Telegram
python3 telegram_publish.py --package results/package.md --photo results/thumbnail.png
```

---

## Зависимости

```bash
pip install google-genai google-api-python-client google-auth-oauthlib httpx yt-dlp
```
