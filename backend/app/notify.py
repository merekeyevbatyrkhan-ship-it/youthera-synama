"""Уведомления через Telegram Bot API (без сторонних библиотек).

Взрослый привязывает Telegram сам: открывает t.me/<бот>?start=<код> из админки или со
страницы партнёра. Пока привязки нет, запрос уходит в чат команды для ручной пересылки,
а канал заявки помечается 'manual' — это честно видно в админке и метрике.
"""
import json
import logging
import urllib.request

log = logging.getLogger("synama.notify")


def telegram_call(bot_token: str, method: str, payload: dict) -> dict | None:
    if not bot_token:
        return None
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token}/{method}",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read())
    except Exception as exc:  # сеть, неверный chat_id и т.п. — не роняем заявку
        log.warning("telegram %s failed: %s", method, exc)
        return None


def send_telegram(bot_token: str, chat_id: str, text: str, button: tuple[str, str] | None = None) -> bool:
    if not bot_token or not chat_id:
        return False
    payload = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if button and button[1].startswith("https://"):  # Telegram принимает только внешние ссылки
        payload["reply_markup"] = {"inline_keyboard": [[{"text": button[0], "url": button[1]}]]}
    res = telegram_call(bot_token, "sendMessage", payload)
    return bool(res and res.get("ok"))


class Notifier:
    def __init__(self, bot_token: str, team_chat_id: str, sender=send_telegram):
        self.bot_token = bot_token
        self.team_chat_id = team_chat_id
        self.sender = sender

    def send(self, chat_id: str, text: str, button: tuple[str, str] | None = None) -> bool:
        return self.sender(self.bot_token, chat_id, text, button)

    def notify_adult(self, adult, message: str, team_message: str, button: tuple[str, str] | None = None) -> str:
        """Возвращает канал: 'telegram' (ушло взрослому) или 'manual' (переслать вручную)."""
        chat_id = adult["telegram_chat_id"] if adult else None
        if chat_id and self.send(chat_id, message, button):
            return "telegram"
        if self.team_chat_id:
            self.send(self.team_chat_id, team_message)
        return "manual"

    def notify_team(self, text: str) -> None:
        if self.team_chat_id:
            self.send(self.team_chat_id, text)
