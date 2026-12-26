"""Optional: send a plain Telegram text (used for notifications only)."""
import requests

from config import env


def send_message(text):
    token, chat = env("TELEGRAM_BOT_TOKEN"), env("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat, "text": text[:4096], "disable_web_page_preview": "true"}, timeout=30)
    r.raise_for_status()
