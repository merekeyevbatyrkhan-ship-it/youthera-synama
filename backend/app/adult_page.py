"""Конфиденциальный ответ наставника по ссылке /a/{token}. Работает без JavaScript."""
from urllib.parse import quote, urlencode

from .layout import brand, error_attrs, error_hint, esc, options, oral_time, page
from .probes import localize

T = {
    "ru": {
        "title": "Запрос на пробу", "grade": " класс",
        "erased": "Данные запроса удалены. Отвечать больше не нужно.",
        "online": "Когда и как подключиться?",
        "online_hint": "Опишите день, время и способ подключения через организацию. Без телефонов и ссылок.",
        "online_ph": "Суббота, 11:00, видеосвязь через школу",
        "online_example": "Ещё пример — в пятницу в 15:00, в онлайн-классе школы.",
        "reply": "Когда и куда прийти?",
        "reply_hint": "Укажите день, время и место в организации. Школьник увидит ваш ответ. Без телефонов и ссылок.",
        "reply_ph": "В субботу в 11:00, библиотека, стойка у входа",
        "example": "Или так — в пятницу в 15:00, холл школы у кабинета 12.",
        "need_reply": "Чтобы подтвердить, напишите день, время и место встречи.",
        "privacy": "Уберите номера телефонов, почту и ссылки. Затем отправьте ответ ещё раз.",
        "confirm": "Подтвердить", "decline": "Не могу",
        "reason": "Причина отказа для команды", "skip": "Можно не указывать",
        "busy": "Нет времени на этой неделе", "closed": "Проба больше не проводится",
        "schedule": "Школьник увидит ваш ответ", "finish": "После встречи",
        "follow_up": "Сохраните эту личную ссылку. Если планы изменятся, сообщите команде. После встречи откройте ссылку и отметьте результат.",
        "completed": "Проба прошла", "not_completed": "Встреча не состоялась", "repeat": "Пригласить снова",
        "done": "Спасибо! Ответ сохранён.", "nothing": "Больше ничего делать не нужно. Спасибо!",
        "feedback": "Отзыв школьника", "test": "Тестовая проба для демонстрации.",
        "fb": "Что получилось у школьника?",
        "fb_hint": "Необязательно. Отзыв увидят все, у кого есть ссылка на паспорт. Без имён и контактов.",
        "fb_ph": "Сам собрал букет и рассчитал стоимость.",
        "passport": "Открыть паспорт пробы",
        "relay_title": "Эстафета наставников",
        "relay_text": "Пригласите коллегу провести свою пробу. Поделитесь приглашением или скопируйте ссылку.",
        "relay_msg": "Предлагаю показать школьникам Уральска свою профессию. Достаточно короткой встречи и простой задачи.",
        "relay_url": "Ссылка для коллеги", "poster": "Плакат с QR-кодом для печати на A4",
        "statuses": {
            "requested": "Ждёт вашего ответа", "confirmed": "Вы подтвердили",
            "declined": "Вы отказались", "cancelled": "Запрос отменён",
            "completed": "Проба прошла", "not_completed": "Проба не состоялась",
            "repeat_invited": "Вы пригласили снова",
        },
    },
    "kk": {
        "title": "Сынамаға сұраныс", "grade": "-сынып",
        "erased": "Сұраныс деректері өшірілді. Жауап беру қажет емес.",
        "online": "Қашан және қалай қосылуға болады?",
        "online_hint": "Күнін, уақытын және ұйым арқылы қосылу жолын жазыңыз. Телефон мен сілтеме қоспаңыз.",
        "online_ph": "Сенбі күні сағат 11:00-де, мектеп арқылы бейнебайланыс",
        "online_example": "Тағы бір мысал — жұма күні сағат 15:00-де, мектептің онлайн сыныбында.",
        "reply": "Қашан және қайда келу керек?",
        "reply_hint": "Кездесудің күнін, уақытын және ұйымдағы орнын жазыңыз. Оқушы жауабыңызды көреді. Телефон мен сілтеме қоспаңыз.",
        "reply_ph": "Сенбі күні сағат 11:00-де, кітапханаға кіреберісте",
        "example": "Тағы бір мысал — жұма күні сағат 15:00-де, мектепте, 12-кабинеттің алдында.",
        "need_reply": "Растау үшін кездесудің күнін, уақытын және орнын жазыңыз.",
        "privacy": "Телефон нөмірін, пошта мекенжайын және сілтемелерді өшіріп, жауапты қайта жіберіңіз.",
        "confirm": "Растау", "decline": "Қабылдай алмаймын",
        "reason": "Бас тарту себебі (топ үшін)", "skip": "Көрсету міндетті емес",
        "busy": "Осы аптада уақытым жоқ", "closed": "Сынама енді өткізілмейді",
        "schedule": "Оқушы жауабыңызды көреді", "finish": "Кездесуден кейін",
        "follow_up": "Жеке сілтемені сақтаңыз. Жоспарыңыз өзгерсе, топқа хабарлаңыз. Кездесуден кейін сілтемені ашып, нәтижені белгілеңіз.",
        "completed": "Сынама өтті", "not_completed": "Кездесу өтпеді", "repeat": "Тағы шақыру",
        "done": "Рақмет! Жауап сақталды.", "nothing": "Басқа әрекет қажет емес. Рақмет!",
        "feedback": "Оқушының пікірі", "test": "Бұл — көрсетуге арналған үлгі.",
        "fb": "Оқушы нені жақсы орындады?",
        "fb_hint": "Міндетті емес. Пікірді паспорт сілтемесі бар кез келген адам көреді. Аты-жөні мен байланыс деректерін жазбаңыз.",
        "fb_ph": "Гүл шоғын өзі жинап, бағасын есептеді.",
        "passport": "Сынама паспортын ашу",
        "relay_title": "Тәлімгерлер эстафетасы",
        "relay_text": "Әріптесіңізді өз сынамасын өткізуге шақырыңыз. Шақыруды жіберіңіз немесе сілтемені көшіріңіз.",
        "relay_msg": "Орал оқушыларын өз мамандығыңызбен таныстырып көріңіз. Қысқа кездесу мен қарапайым тапсырма жеткілікті.",
        "relay_url": "Әріптеске арналған сілтеме", "poster": "A4 парағына басып шығаруға арналған QR-кодты плакат",
        "statuses": {
            "requested": "Жауабыңызды күтеді", "confirmed": "Сіз растадыңыз",
            "declined": "Сіз бас тарттыңыз", "cancelled": "Сұраныс тоқтатылды",
            "completed": "Сынама өтті", "not_completed": "Сынама болмады",
            "repeat_invited": "Сіз тағы шақырдыңыз",
        },
    },
}

CSS = """
.request{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
.status{padding:5px 10px;background:var(--brand-soft);color:var(--brand);font-size:14px;font-weight:700;border-radius:10px}
.answer{white-space:pre-wrap;border-left:4px solid var(--accent);padding-left:12px;font-weight:650}
.share{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}.share a{flex:auto}
.card label:first-child{margin-top:0;font-size:17px}
.copy{user-select:all}
"""


def render(row, probe: dict, lang: str, message: str | None = None, links: dict | None = None,
           error: str | None = None, reply: str | None = None, feedback: str | None = None) -> str:
    lang = lang if lang in T else "ru"
    tx = T[lang]
    card = localize(probe, lang, include_where=False)
    status = row["status"]
    other = "kk" if lang == "ru" else "ru"
    created = oral_time(row["created_at"])
    body = brand(lang, f"?lang={other}")
    if row["nickname"] == "—":
        return page(tx["title"], body + f'<h1>{esc(tx["title"])}</h1><p class="note">{esc(tx["erased"])}</p>', lang)
    body += f"""<div class="request"><strong>{esc(tx["title"])}</strong>
<time class="small muted" datetime="{created.isoformat()}">{created:%d.%m.%Y · %H:%M} UTC+5</time></div>"""
    if message:
        body += f'<p class="ok" role="status">{esc(message)}</p>'
    if row["is_test_probe"] or row["is_demo"]:
        body += f'<p class="note">{esc(tx["test"])}</p>'
    body += f"""<div class="card"><div class="request">
<strong>{esc(row["nickname"])}, {row["grade"]}{esc(tx["grade"])}</strong>
<span class="status">{esc(tx["statuses"].get(status, status))}</span></div>
<h1>{esc(card["title"])}</h1><p>{esc(card["what_to_do"])}</p>
<p class="muted small">{esc(card["duration_label"])} · {esc(card["format_label"])}</p></div>"""

    def button(action: str, secondary=False) -> str:
        # Отказ не зависит от обязательного поля времени и места.
        cls = "btn wide sec" if secondary else "btn wide"
        bypass = " formnovalidate" if secondary else ""
        return f'<button class="{cls}" type="submit" name="action" value="{action}"{bypass}>{esc(tx[action])}</button>'

    def text_area(name, label, value, max_len, attrs=""):
        error_block = f'<div role="alert">{error_hint(name, error)}</div>' if error else ""
        return (f'<label for="{name}">{esc(tx[label])}<span class="hint">{esc(tx[label + "_hint"])}</span></label>'
                f'<textarea id="{name}" name="{name}" maxlength="{max_len}"{attrs}{error_attrs(name, error)} '
                f'placeholder="{esc(tx[label + "_ph"])}">{esc(value)}</textarea>{error_block}')

    actions = ""
    if status == "requested":
        online = card["district"] == "online"
        example = tx["online_example" if online else "example"]
        actions = text_area("reply", "online" if online else "reply", reply, 300, ' minlength="5" required')
        reasons = [("", tx["skip"]), ("busy", tx["busy"]), ("closed", tx["closed"])]
        actions += (f'<p class="muted small">{esc(example)}</p>{button("confirm")}'
                    f'<details><summary>{esc(tx["reason"])}</summary><label class="small" for="decline_reason">'
                    f'{esc(tx["skip"])}</label><select id="decline_reason" name="decline_reason">'
                    f'{options(reasons, "")}</select></details>{button("decline", True)}')
    elif status == "confirmed":
        if row["adult_reply"]:
            body += (f'<section class="card"><h2>{esc(tx["schedule"])}</h2>'
                     f'<p class="answer">{esc(row["adult_reply"])}</p><p class="muted">{esc(tx["follow_up"])}</p></section>')
        actions = (f'<h2>{esc(tx["finish"])}</h2>' + text_area("adult_feedback", "fb", feedback, 200)
                   + button("completed") + button("not_completed", True))
    elif status == "completed":
        actions = button("repeat")
    if error and status not in ("requested", "confirmed"):
        body += f'<p class="err" role="alert">{esc(error)}</p>'
    if actions:
        cls = "" if status == "completed" else ' class="card"'
        body += f'<form method="post" action="?lang={lang}"{cls}>{actions}</form>'
    else:
        body += f'<p class="muted">{esc(tx["nothing"])}</p>'
    if row["student_feedback"]:
        body += f'<dl class="card"><dt>{esc(tx["feedback"])}</dt><dd>{esc(row["student_feedback"])}</dd></dl>'

    links = links or {}
    if status in ("completed", "repeat_invited"):
        if links.get("passport"):
            body += f'<a class="btn wide sec" href="{esc(links["passport"])}?lang={lang}">{esc(tx["passport"])}</a>'
        if links.get("relay"):
            # Делимся только ссылкой на анкету, никогда — приватной ссылкой на эту страницу.
            relay = links["relay"] + ("&lang=kk" if lang == "kk" else "")
            wa = quote(tx["relay_msg"] + " " + relay, safe="")
            tg = urlencode({"url": relay, "text": tx["relay_msg"]})
            body += f"""<section class="card"><h2>{esc(tx["relay_title"])}</h2><p>{esc(tx["relay_text"])}</p>
<div class="share"><a class="btn" href="https://wa.me/?text={wa}" rel="noreferrer noopener">WhatsApp</a>
<a class="btn" href="https://t.me/share/url?{esc(tg)}" rel="noreferrer noopener">Telegram</a></div>
<label for="relay">{esc(tx["relay_url"])}</label>
<input id="relay" class="copy" type="text" readonly value="{esc(relay)}"></section>"""
    if links.get("poster") and status in ("confirmed", "completed", "repeat_invited"):
        body += f'<a class="btn wide sec" href="{esc(links["poster"])}">{esc(tx["poster"])}</a>'
    return page(tx["title"], body, lang, extra_css=CSS)


def need_reply_message(lang: str) -> str:
    return T.get(lang, T["ru"])["need_reply"]


def privacy_message(lang: str) -> str:
    return T.get(lang, T["ru"])["privacy"]


def done_message(lang: str) -> str:
    return T.get(lang, T["ru"])["done"]
