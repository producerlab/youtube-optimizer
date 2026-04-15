"""
Авторизация в YouTube API.
Запускать один раз: python3 youtube_auth.py
Сохраняет токен в credentials/token.json — дальше используется автоматически.
"""

import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

CREDENTIALS_DIR = os.path.join(os.path.dirname(__file__), "credentials")
CLIENT_SECRET = os.path.join(CREDENTIALS_DIR, next(
    f for f in os.listdir(CREDENTIALS_DIR) if f.startswith("client_secret")
))
TOKEN_FILE = os.path.join(CREDENTIALS_DIR, "token.json")


def get_credentials():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        print(f"✅ Токен сохранён: {TOKEN_FILE}")

    return creds


if __name__ == "__main__":
    get_credentials()
    print("✅ Авторизация прошла успешно!")
