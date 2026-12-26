"""Sends you a short message (with a link) by email and/or Telegram. Both are optional."""
import logging
import smtplib
from email.message import EmailMessage

import tg
from config import env, env_int

log = logging.getLogger("notify")


def base_url():
    return env("APP_BASE_URL", "http://localhost:8000").rstrip("/")


def notify(text, path=None):
    body = text + (f"\n{base_url()}{path}" if path else "")
    log.info("NOTIFY: %s", body.replace("\n", " | "))
    host, to = env("SMTP_HOST"), env("NOTIFY_EMAIL_TO")
    if host and to:
        try:
            msg = EmailMessage()
            msg["Subject"] = text.splitlines()[0][:120]
            msg["From"] = env("SMTP_USER") or to
            msg["To"] = to
            msg.set_content(body)
            port = env_int("SMTP_PORT", 587)
            if port == 465:
                server = smtplib.SMTP_SSL(host, port, timeout=30)
            else:
                server = smtplib.SMTP(host, port, timeout=30)
                server.starttls()
            with server:
                if env("SMTP_USER"):
                    server.login(env("SMTP_USER"), env("SMTP_PASSWORD", ""))
                server.send_message(msg)
        except Exception as e:
            log.error("Email notify failed: %s", e)
    try:
        tg.send_message(body)
    except Exception as e:
        log.error("Telegram notify failed: %s", e)
