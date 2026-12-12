"""Страница взрослого по секретной ссылке /a/{token}.

Без регистрации, без JavaScript, весит несколько КБ — открывается в любом
мессенджере на любом телефоне. Взрослый подтверждает, отказывается,
отмечает «проба прошла» и может пригласить школьника снова.
"""
from html import escape
from urllib.parse import quote

from .probes import localize

T = {
    "ru": {
        "title": "Запрос на пробу",
        "student": "Школьник(-ца)",
        "grade": "класс",
        "probe": "Проба",
        "duration": "Длительность",
        "status": "Статус",
        "reply_label": "Когда и куда прийти (увидит только этот школьник). Не пишите личный номер — лучше адрес организации и время.",
        "reply_ph": "Например: суббота 11:00, ул. ..., вход со двора",
        "need_reply": "Чтобы подтвердить, напишите день, время и место встречи.",
        "confirm": "Подтвердить",
        "decline": "Не могу",
        "completed": "Проба прошла",
        "not_completed": "Не пришёл / не получилось",
        "repeat": "Пригласить снова",
        "done": "Спасибо! Ответ сохранён.",
        "nothing": "Действий больше не требуется. Спасибо!",
        "feedback": "Отзыв школьника",
        "test_note": "Это тестовая проба для демонстрации продукта.",
        "lang_switch": "Қазақша",
        "fb_label": "Что получилось у школьника? (необязательно — появится в его «Паспорте проб»)",
        "fb_ph": "Например: сам собрал букет и посчитал цену",
        "passport": "Запись в «Паспорте проб» школьника",
        "relay_title": "Эстафета наставников",
        "relay_text": "Позовите коллегу из другой профессии — пусть тоже проведёт пробу. Отправьте ему эту ссылку:",
        "relay_msg": "Я провёл(а) пробу профессии для школьника через «Сынама». Попробуйте и вы — это 1–2 часа:",
        "poster": "Плакат с QR-кодом для вашей организации (A4, печать)",
        "statuses": {
            "requested": "Ждёт вашего ответа", "confirmed": "Вы подтвердили",
            "declined": "Вы отказались", "cancelled": "Школьник отменил запрос",
            "completed": "Проба прошла", "not_completed": "Проба не состоялась",
            "repeat_invited": "Вы пригласили снова",
        },
    },
    "kk": {
        "title": "Сынамаға сұраныс",
        "student": "Оқушы",
        "grade": "сынып",
        "probe": "Сынама",
        "duration": "Ұзақтығы",
        "status": "Мәртебе",
        "reply_label": "Қашан және қайда келу керек (тек осы оқушы көреді). Жеке нөміріңізді жазбаңыз — ұйымның мекенжайы мен уақыты жақсырақ.",
        "reply_ph": "Мысалы: сенбі 11:00, ... көшесі",
        "need_reply": "Растау үшін кездесудің күнін, уақытын және орнын жазыңыз.",
        "confirm": "Растау",
        "decline": "Мүмкін емес",
        "completed": "Сынама өтті",
        "not_completed": "Келмеді / болмады",
        "repeat": "Тағы шақыру",
        "done": "Рахмет! Жауап сақталды.",
        "nothing": "Басқа әрекет қажет емес. Рахмет!",
        "feedback": "Оқушының пікірі",
        "test_note": "Бұл өнімді көрсетуге арналған сынақ сынамасы.",
        "lang_switch": "Русский",
        "fb_label": "Оқушыда не шықты? (міндетті емес — оның «Сынамалар паспортында» көрінеді)",
        "fb_ph": "Мысалы: гүл шоғын өзі жинап, бағасын есептеді",
        "passport": "Оқушының «Сынамалар паспортындағы» жазба",
        "relay_title": "Тәлімгерлер эстафетасы",
        "relay_text": "Басқа мамандықтағы әріптесіңізді шақырыңыз — ол да сынама өткізсін. Оған осы сілтемені жіберіңіз:",
        "relay_msg": "Мен «Сынама» арқылы оқушыға мамандық сынамасын өткіздім. Сіз де байқап көріңіз — 1–2 сағат:",
        "poster": "Ұйымыңызға арналған QR-кодты плакат (A4, басып шығару)",
        "statuses": {
            "requested": "Жауабыңызды күтеді", "confirmed": "Сіз растадыңыз",
            "declined": "Сіз бас тарттыңыз", "cancelled": "Оқушы сұранысты болдырмады",
            "completed": "Сынама өтті", "not_completed": "Сынама болмады",
            "repeat_invited": "Сіз тағы шақырдыңыз",
        },
    },
}

CSS = """
body{font-family:system-ui,-apple-system,Roboto,sans-serif;margin:0;background:#f5f3ef;color:#1d1d1b}
main{max-width:520px;margin:0 auto;padding:20px 16px 40px}
h1{font-size:22px;margin:8px 0 16px}
.card{background:#fff;border-radius:14px;padding:16px;margin-bottom:14px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
dt{font-size:13px;color:#6b6b66;margin-top:10px}dd{margin:2px 0 0;font-size:16px}
.badge{display:inline-block;background:#fff3cd;padding:4px 10px;border-radius:99px;font-size:14px}
.badge.good{background:#e6f6ec;color:#17603a}
.note{font-size:13px;color:#8a5a00;background:#fff8e6;border-radius:10px;padding:8px 10px}
.ok{background:#e6f6ec;color:#17603a;padding:10px;border-radius:10px}
.err{background:#fbe9e7;color:#b3261e;padding:10px;border-radius:10px}
label{font-size:14px;display:block;margin-bottom:6px}
textarea{width:100%;box-sizing:border-box;min-height:70px;font:inherit;padding:10px;border-radius:10px;border:1px solid #ccc}
button{font:inherit;font-size:16px;border:0;border-radius:12px;padding:14px;width:100%;margin-top:10px;cursor:pointer}
.primary{background:#1f6f5c;color:#fff}.secondary{background:#e9e6df;color:#1d1d1b}
a.lang{float:right;font-size:14px;color:#1f6f5c}
.share a{display:inline-block;margin:8px 8px 0 0;background:#1f6f5c;color:#fff;border-radius:10px;padding:10px 14px;text-decoration:none}
input.copy{width:100%;box-sizing:border-box;font:inherit;padding:10px;border:1px solid #ccc;border-radius:10px}
a.plain{color:#1f6f5c}
"""


def render(row, probe: dict, lang: str, message: str | None = None, links: dict | None = None,
           error: str | None = None) -> str:
    lang = lang if lang in T else "ru"
    tx = T[lang]
    card = localize(probe, lang)
    status = row["status"]
    other = "kk" if lang == "ru" else "ru"

    def btn(action: str, label: str, cls: str = "primary") -> str:
        return f'<button class="{cls}" name="action" value="{action}">{escape(label)}</button>'

    actions = ""
    if status == "requested":
        actions = (f'<label for="reply">{escape(tx["reply_label"])}</label>'
                   f'<textarea id="reply" name="reply" maxlength="300" minlength="5" required placeholder="{escape(tx["reply_ph"])}"></textarea>'
                   + btn("confirm", tx["confirm"]) + btn("decline", tx["decline"], "secondary"))
    elif status == "confirmed":
        actions = (f'<label for="adult_feedback">{escape(tx["fb_label"])}</label>'
                   f'<textarea id="adult_feedback" name="adult_feedback" maxlength="200" placeholder="{escape(tx["fb_ph"])}"></textarea>'
                   + btn("completed", tx["completed"]) + btn("not_completed", tx["not_completed"], "secondary"))
    elif status == "completed":
        actions = btn("repeat", tx["repeat"])

    form = (f'<form method="post" action="?lang={lang}" class="card">{actions}</form>' if actions
            else f'<p class="card">{escape(tx["nothing"])}</p>')
    feedback = (f'<div class="card"><dt>{escape(tx["feedback"])}</dt><dd>{escape(row["student_feedback"])}</dd></div>'
                if row["student_feedback"] else "")
    flash = f'<p class="ok">{escape(message)}</p>' if message else ""
    if error:
        flash += f'<p class="err" role="alert">{escape(error)}</p>'
    test_note = f'<p class="note">{escape(tx["test_note"])}</p>' if probe["is_test"] else ""
    links = links or {}
    extra = ""
    if links.get("passport") and status in ("completed", "repeat_invited"):
        extra += f'<p class="card"><a class="plain" href="{escape(links["passport"])}">✓ {escape(tx["passport"])}</a></p>'
    if links.get("relay") and status in ("completed", "repeat_invited"):
        text = quote(tx["relay_msg"] + " " + links["relay"])
        extra += (f'<div class="card"><b>{escape(tx["relay_title"])}</b><p>{escape(tx["relay_text"])}</p>'
                  f'<input class="copy" readonly value="{escape(links["relay"])}">'
                  f'<div class="share"><a href="https://wa.me/?text={text}">WhatsApp</a>'
                  f'<a href="https://t.me/share/url?url={quote(links["relay"])}&text={quote(tx["relay_msg"])}">Telegram</a></div></div>')
    if links.get("poster") and status in ("confirmed", "completed", "repeat_invited"):
        extra += f'<p class="card"><a class="plain" href="{escape(links["poster"])}">🖨 {escape(tx["poster"])}</a></p>'

    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{escape(tx["title"])} · Сынама</title><style>{CSS}</style></head><body><main>
<a class="lang" href="?lang={other}">{escape(tx["lang_switch"])}</a>
<h1>{escape(tx["title"])}</h1>{flash}{test_note}
<div class="card"><dl>
<dt>{escape(tx["student"])}</dt><dd>{escape(row["nickname"])}, {row["grade"]} {escape(tx["grade"])}</dd>
<dt>{escape(tx["probe"])}</dt><dd>{escape(card["title"])}</dd>
<dd style="color:#555;font-size:14px">{escape(card["what_to_do"])}</dd>
<dt>{escape(tx["duration"])}</dt><dd>{escape(card["duration_label"])} · {escape(card["format_label"])}</dd>
<dt>{escape(tx["status"])}</dt><dd><span class="badge{' good' if status in ('confirmed', 'completed', 'repeat_invited') else ''}">{escape(tx["statuses"].get(status, status))}</span></dd>
</dl></div>{feedback}{form}{extra}</main></body></html>"""


def need_reply_message(lang: str) -> str:
    return T[lang if lang in T else "ru"]["need_reply"]


def done_message(lang: str) -> str:
    return T.get(lang, T["ru"])["done"]
