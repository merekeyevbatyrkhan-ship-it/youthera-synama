"""Telegram-бот «Сынама»: привязывает взрослого к его чату.

Взрослый открывает ссылку t.me/<бот>?start=<link_code> → бот получает "/start <link_code>"
→ сохраняем chat_id → дальше запросы школьников приходят ему автоматически.

Два режима:
  • вебхук на сервере: POST /api/telegram/webhook/<TELEGRAM_WEBHOOK_SECRET>
  • локально без HTTPS: python -m app.bot   (опрос getUpdates)
"""
import time

from .notify import telegram_call

TEXTS = {
    "ru": {
        "linked": "Готово, {name}! Запросы школьников на пробы будут приходить сюда. "
                  "В каждом запросе — ссылка, где можно подтвердить или отказаться.",
        "already": "Вы уже подключены. Новые запросы придут в этот чат.",
        "conflict": "Этот код уже использован. Если вы сменили Telegram, напишите команде «Сынамы».",
        "unknown": "Здравствуйте! Это бот «Сынама» — пробы профессий для школьников Уральска. "
                   "Чтобы получать запросы, откройте персональную ссылку от команды или заполните анкету партнёра на сайте.",
    },
    "kk": {
        "linked": "Дайын, {name}! Оқушылардың сынамаға сұраныстары осында келеді. "
                  "Әр сұраныста растауға не бас тартуға болатын сілтеме бар.",
        "already": "Сіз бұрын қосылғансыз. Жаңа сұраныстар осы чатқа келеді.",
        "conflict": "Бұл код бұрын қолданылған. Telegram аккаунтыңыз өзгерсе, «Сынама» тобына жазыңыз.",
        "unknown": "Сәлеметсіз бе! Бұл «Сынама» боты — Орал оқушыларына арналған мамандық сынамалары. "
                   "Сұраныстарды алу үшін команданың жеке сілтемесін ашыңыз немесе сайттағы серіктес сауалнамасын толтырыңыз.",
    },
}


def handle_update(update: dict, catalog, notifier) -> str | None:
    """Обработать одно обновление Telegram. Возвращает отправленный ответ (для тестов)."""
    msg = update.get("message") or {}
    text = (msg.get("text") or "").strip()
    chat_id = (msg.get("chat") or {}).get("id")
    if not chat_id:
        return None
    command = text.split(maxsplit=1)[0].split("@")[0] if text else ""
    if command == "/id":  # команда узнаёт номер своего чата для TELEGRAM_TEAM_CHAT_ID
        reply = f"chat_id: {chat_id}"
        notifier.send(str(chat_id), reply)
        return reply
    if command != "/start":
        return None
    # Ники и личные ссылки на встречи нельзя рассылать в группы. /id там остаётся доступной.
    if msg["chat"].get("type", "private") != "private" or str(chat_id).startswith("-"):
        return None
    parts = text.split(maxsplit=1)
    adult, result = catalog.link_telegram(parts[1].strip(), str(chat_id)) if len(parts) > 1 else (None, "unknown")
    lang = adult["lang"] if adult and adult["lang"] in TEXTS else "ru"
    if result == "linked":
        reply = TEXTS[lang]["linked"].format(name=adult["name"])
        notifier.notify_team(f"Взрослый «{adult['name']}» ({adult['id']}) подключил Telegram.")
    elif result == "conflict":
        reply = TEXTS[lang]["conflict"]
        notifier.notify_team(f"Попытка подключить наставника {adult['id']} из другого чата. Привязка не изменена.")
    elif result == "already":
        reply = TEXTS[lang]["already"]
    else:
        reply = TEXTS["ru"]["unknown"] + "\n\n" + TEXTS["kk"]["unknown"]
    notifier.send(str(chat_id), reply)
    return reply


def set_webhook(bot_token: str, url: str, secret: str) -> dict | None:
    return telegram_call(bot_token, "setWebhook", {"url": url, "secret_token": secret,
                                                   "allowed_updates": ["message"]})


def bot_username(bot_token: str) -> str | None:
    res = telegram_call(bot_token, "getMe", {})
    return res["result"].get("username") if res and res.get("ok") else None


def poll_forever(settings) -> None:  # pragma: no cover — ручной режим для локальной разработки
    from .db import Database
    from .notify import Notifier
    from .probes import Catalog

    catalog = Catalog(Database(settings.db_path, settings.db_schema))
    notifier = Notifier(settings.telegram_bot_token, settings.telegram_team_chat_id)
    telegram_call(settings.telegram_bot_token, "deleteWebhook", {})
    offset = 0
    print("Бот запущен (getUpdates). Ctrl+C — остановить.")
    while True:
        res = telegram_call(settings.telegram_bot_token, "getUpdates", {"offset": offset, "timeout": 25}) or {}
        for upd in res.get("result", []):
            offset = upd["update_id"] + 1
            handle_update(upd, catalog, notifier)
        if not res:
            time.sleep(3)


if __name__ == "__main__":  # pragma: no cover
    from .config import Settings

    s = Settings.from_env()
    if not s.telegram_bot_token:
        raise SystemExit("Задайте TELEGRAM_BOT_TOKEN")
    poll_forever(s)
