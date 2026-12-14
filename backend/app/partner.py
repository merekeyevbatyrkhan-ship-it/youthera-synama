"""Анкета наставника. Предложение доступно школьникам только после проверки командой."""
from urllib.parse import urlencode

from fastapi import Request
from fastapi.responses import HTMLResponse

from .config import client_ip
from .contacts import contains_personal_data
from .forms import Form, choice_lists, probe_from_form
from .layout import brand, error_attrs, error_hint, esc, field, options, page
from .probes import ProbeDataError, validate_probe

T = {
    "ru": {
        "title": "Стать наставником «Сынама»",
        "intro": "Предложите школьникам Уральска попробовать вашу профессию на короткой встрече.",
        "time": "Анкета на 3–5 минут", "free": "Бесплатно, без регистрации",
        "about": "Контакт для команды", "name": "Как к вам обращаться",
        "contact": "Телефон или Telegram", "contact_hint": "Имя и контакт видит только команда «Сынамы».",
        "probe": "Что попробует школьник", "org": "Организация",
        "org_hint": "Название без адреса. Оно появится в карточке пробы.",
        "adult_role": "Ваша профессия (необязательно)", "adult_role_hint": "Например, фотограф",
        "default_role": "Наставник", "guide": "Как описать пробу",
        "sample": "Пример для анкеты",
        "guide_text": "Начните с действия и результата. Укажите 2–3 шага, которые школьник выполнит сам. "
                      "Добавьте проверку результата и один вопрос о вашей профессии.",
        "safety": "Заложите время на знакомство и уборку. Если нужна спецодежда, укажите это. "
                  "Следите за безопасностью, не оставляйте школьника одного с инструментами.",
        "sample_text": "Фотограф предлагает снять пять предметов для каталога. Школьник ставит свет, "
                       "снимает и выбирает лучший кадр. Готово, когда есть пять чётких фото и школьник может объяснить выбор.",
        "p_title": "Название пробы", "p_title_hint": "Например, «Снять пять фото для каталога»",
        "what_to_do": "Что школьник сделает сам", "what_to_do_hint": "Поставит свет, снимет предметы и выберет лучший кадр.",
        "success": "Как понять, что получилось", "success_hint": "Пять чётких фото. Школьник объясняет, почему выбрал этот кадр.",
        "setup": "Условия встречи", "interest": "Главное направление", "format": "Формат",
        "duration_hours": "Сколько займёт встреча", "min_grade": "С класса", "max_grade": "По класс",
        "capacity": "Число мест", "district": "Район или онлайн",
        "optional": "Дополнить пробу (необязательно)", "extra": "Другие направления",
        "question": "Какой вопрос вам задать", "question_hint": "Что в вашей работе оказалось неожиданным?",
        "where": "Где встретиться", "where_hint": "Школьник увидит это после подтверждения. Время вы согласуете в ответе.",
        "consent": "Согласен получать запросы школьников через «Сынаму». Проведу встречу днём в организации или по видео. "
                   "Не буду просить личные данные ребёнка.",
        "privacy": "Школьники увидят вашу профессию, организацию и описание пробы. Место встречи откроется после "
                   "подтверждения. Вы можете попросить команду удалить данные.",
        "send": "Отправить на проверку", "check": "Проверьте отмеченные поля",
        "need_consent": "Подтвердите согласие на условия встречи.",
        "required": "Заполните это поле.", "short": "Минимум {n} символа.",
        "long": "Сократите текст до {n} символов.", "choose": "Выберите значение из списка.",
        "range": "Конечный класс должен быть не ниже начального.",
        "too_many": "Слишком много анкет. Вы сможете отправить форму через час.",
        "no_pd": "Уберите телефоны, почту и ссылки. Контакт укажите в начале анкеты.",
        "thanks": "Спасибо! Команда получила вашу анкету.", "next": "Что дальше",
        "review": "Команда проверит пробу и свяжется с вами, если нужны уточнения. Школьники увидят карточку после одобрения.",
        "tg_btn": "Подключить Telegram", "tg": "Откройте бота и нажмите Start. Запросы школьников придут в этот чат.",
        "private": "Ссылка одноразовая. Не пересылайте её другим людям.",
        "no_tg": "Команда договорится с вами, как передавать запросы школьников.",
        "relay": "Вас пригласил коллега. Предложите свою пробу и продолжите эстафету наставников.",
    },
    "kk": {
        "title": "«Сынама» тәлімгері болу",
        "intro": "Орал оқушыларына қысқа кездесу кезінде мамандығыңызды байқап көруге мүмкіндік беріңіз.",
        "time": "Сауалнамаға 3–5 минут кетеді", "free": "Тегін, тіркелудің қажеті жоқ",
        "about": "Топқа арналған байланыс деректері", "name": "Сізге қалай жүгінейік",
        "contact": "Телефон немесе Telegram", "contact_hint": "Атыңыз бен байланыс дерегіңізді тек «Сынама» тобы көреді.",
        "probe": "Оқушы не істеп көреді", "org": "Ұйым",
        "org_hint": "Мекенжайсыз атауы. Оны оқушы сынама парағынан көреді.",
        "adult_role": "Мамандығыңыз (міндетті емес)", "adult_role_hint": "Мысалы, фотограф",
        "default_role": "Тәлімгер", "guide": "Сынаманы қалай сипаттауға болады",
        "sample": "Сауалнамаға арналған мысал",
        "guide_text": "Атауында әрекет пен нәтижені көрсетіңіз. Оқушы өзі орындайтын 2–3 қадамды жазыңыз. "
                      "Нәтижені бағалау жолын және мамандығыңыз туралы бір сұрақты қосыңыз.",
        "safety": "Танысуға және жұмыс орнын жинауға уақыт бөліңіз. Арнайы киім қажет болса, ескертіңіз. "
                  "Қауіпсіздікті қадағалаңыз, оқушыны құралдармен жалғыз қалдырмаңыз.",
        "sample_text": "Фотограф каталог үшін бес затты түсіруді ұсынады. Оқушы жарықты реттейді, заттарды түсіреді "
                       "де, ең жақсы кадрды таңдайды. Нәтижесінде бес анық сурет шығады, оқушы өз таңдауын түсіндіреді.",
        "p_title": "Сынама атауы", "p_title_hint": "Мысалы, «Каталог үшін бес сурет түсіру»",
        "what_to_do": "Оқушы өзі не істейді", "what_to_do_hint": "Жарықты реттейді, заттарды түсіреді де, ең жақсы кадрды таңдайды.",
        "success": "Нәтижені қалай бағалайсыз", "success_hint": "Бес анық сурет бар. Оқушы неліктен осы кадрды таңдағанын түсіндіреді.",
        "setup": "Кездесу шарттары", "interest": "Негізгі бағыт", "format": "Формат",
        "duration_hours": "Кездесу ұзақтығы", "min_grade": "Бастапқы сынып", "max_grade": "Соңғы сынып",
        "capacity": "Орын саны", "district": "Аудан немесе онлайн",
        "optional": "Қосымша мәлімет (міндетті емес)", "extra": "Басқа бағыттар",
        "question": "Сізге қандай сұрақ қоюға болады", "question_hint": "Жұмысыңызда сізді не таңғалдырды?",
        "where": "Кездесу орны", "where_hint": "Оқушы мұны сіз растаған соң көреді. Уақытты жауап бергенде көрсетесіз.",
        "consent": "«Сынама» арқылы оқушылардан сұраныс алуға келісемін. Кездесуді күндіз ұйымда немесе "
                   "бейнебайланыс арқылы өткіземін. Баланың жеке деректерін сұрамаймын.",
        "privacy": "Оқушылар мамандығыңызды, ұйым атауын және сынама сипаттамасын көреді. Кездесу орны растаудан "
                   "кейін көрінеді. Топтан деректеріңізді өшіруді сұрай аласыз.",
        "send": "Тексеруге жіберу", "check": "Белгіленген өрістерді тексеріңіз",
        "need_consent": "Кездесу шарттарына келісіміңізді растаңыз.",
        "required": "Осы өрісті толтырыңыз.", "short": "Кемінде {n} таңба жазыңыз.",
        "long": "Мәтінді {n} таңбаға дейін қысқартыңыз.", "choose": "Тізімнен таңдаңыз.",
        "range": "Соңғы сынып бастапқы сыныптан төмен болмауы керек.",
        "too_many": "Сауалнама тым көп жіберілді. Бір сағаттан кейін қайта жіберіңіз.",
        "no_pd": "Телефон, пошта мен сілтемелерді өшіріңіз. Байланыс дерегін сауалнаманың басында көрсетіңіз.",
        "thanks": "Рақмет! Топ сауалнамаңызды алды.", "next": "Келесі қадам",
        "review": "Топ сынаманы тексеріп, қажет болса, сізбен хабарласады. Мақұлданған соң оқушылар сынаманы көре алады.",
        "tg_btn": "Telegram-ды қосу", "tg": "Ботты ашып, Start түймесін басыңыз. Оқушылардың сұраныстары осы чатқа келеді.",
        "private": "Сілтеме бір рет қолданылады. Оны ешкімге жібермеңіз.",
        "no_tg": "Топ сізбен оқушылардың сұраныстарын қалай жіберетінін келіседі.",
        "relay": "Сізді әріптесіңіз шақырды. Өз сынамаңызды ұсынып, тәлімгерлер эстафетасын жалғастырыңыз.",
    },
}

CSS = """
.intro{display:flex;gap:6px 12px;flex-wrap:wrap;align-items:center;color:var(--muted);font-size:14px;margin:14px 0 24px}
.intro strong{background:var(--accent);color:var(--ink);padding:5px 10px;border-radius:8px}
legend{color:var(--brand);font-size:18px}
.guide{background:var(--brand-soft);border-radius:12px;padding:0 12px;font-size:15px;margin:8px 0}
.guide[open]{padding-bottom:8px}
.row{align-items:end}.row select{display:block}
.check{min-height:44px;margin:4px 0;padding:8px 0}.check + .check{margin-top:0}
.err ul{padding-left:20px;margin:4px 0}.err li a{display:inline-block;padding:6px 0}
@media(max-width:460px){.places{grid-template-columns:1fr}}
"""

# Имя поля, минимальная и максимальная длина. Эти же ограничения использует сервер.
TEXT_LIMITS = {
    "name": (2, 60), "contact": (3, 100), "org": (1, 100), "adult_role": (0, 80),
    "title": (1, 120), "what_to_do": (1, 300), "success": (1, 300), "question": (0, 200), "where": (0, 200),
}
DEFAULTS = {"interest": "hands", "format": "task", "duration_hours": "2", "min_grade": "8",
            "max_grade": "11", "capacity": "2", "district": "center"}


def text_name(lang: str, key: str) -> str:
    return key if key in ("name", "contact") else f"{lang}_{key}"


def choices(lang: str) -> dict:
    lists = choice_lists(lang)
    return {
        "interest": lists["interests"], "format": lists["formats"], "duration_hours": lists["durations"],
        "min_grade": lists["grades"], "max_grade": lists["grades"], "district": lists["districts"],
        "capacity": [(str(n), str(n)) for n in range(1, 11)],
    }


def form_errors(f: Form, lang: str) -> dict:
    tx = T[lang]
    errors = {}
    for key, (minimum, limit) in TEXT_LIMITS.items():
        name = text_name(lang, key)
        value = f.get(name, maxlen=limit + 1)
        if len(value) < minimum:
            errors[name] = tx["short"].format(n=minimum) if minimum > 1 else tx["required"]
        elif len(value) > limit:
            errors[name] = tx["long"].format(n=limit)
        elif key not in ("name", "contact") and contains_personal_data(value):
            errors[name] = tx["no_pd"]
    for name, items in choices(lang).items():
        if f.get(name) not in {value for value, _ in items}:
            errors[name] = tx["choose"]
    if "min_grade" not in errors and "max_grade" not in errors and f.int("min_grade", 8) > f.int("max_grade", 11):
        errors["max_grade"] = tx["range"]
    if not f.flag("consent"):
        errors["consent"] = tx["need_consent"]
    return errors


def render_form(lang: str, values: dict | None = None, error: str | None = None, ref: str = "",
                relay: bool = False, errors: dict | None = None, preview: bool = False) -> str:
    tx, v, ch = T[lang], values or {}, choices(lang)
    errors = errors or {}
    other = "kk" if lang == "ru" else "ru"
    switch = {"lang": other, **({"ref": ref} if ref else {})}

    def text(key: str) -> str:
        name = text_name(lang, key)
        label = "p_title" if key == "title" else key
        minimum, limit = TEXT_LIMITS[key]
        return field(name, tx[label], v.get(name), tx.get(label + "_hint", ""),
                     required=bool(minimum), maxlength=limit, error=errors.get(name),
                     textarea=key in ("what_to_do", "success"))

    def select(name: str) -> str:
        err = errors.get(name)
        items = options(ch[name], v.get(name, DEFAULTS[name]))
        return (f'<div><label for="{name}">{esc(tx[name])}</label>'
                f'<select id="{name}" name="{name}"{error_attrs(name, err)}>{items}</select>'
                f'{error_hint(name, err)}</div>')

    body = brand(lang, "?" + urlencode(switch))
    body += f'<h1>{esc(tx["title"])}</h1>'
    if relay:
        body += f'<p class="ok">{esc(tx["relay"])}</p>'
    body += (f'<p>{esc(tx["intro"])}</p><div class="intro"><strong>{esc(tx["time"])}</strong>'
             f'<span>{esc(tx["free"])}</span></div>')
    if error:
        body += f'<p role="alert" class="err">{esc(error)}</p>'
    if errors:
        names = {text_name(lang, key): ("p_title" if key == "title" else key) for key in TEXT_LIMITS}
        names["consent"] = "need_consent"
        links = "".join(f'<li><a href="#{name}">{esc(tx[names.get(name, name)])}</a></li>' for name in errors)
        body += f'<div role="alert" class="err">{esc(tx["check"])}<ul>{links}</ul></div>'
    extra = v.get("interests_extra", [])
    extra = extra if isinstance(extra, list) else [extra]
    extras = "".join(f'<label class="check"><input type="checkbox" name="interests_extra" value="{i}"'
                     f'{" checked" if i in extra else ""}> {esc(lbl)}</label>' for i, lbl in ch["interest"])
    opened = " open" if extra or v.get(f"{lang}_question") or v.get(f"{lang}_where") else ""
    consent = errors.get("consent")
    checked = " checked" if v.get("consent") else ""
    body += f"""
<form method="post" action="/partner?lang={lang}">
<input type="hidden" name="ref" value="{esc(ref)}">
<input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<fieldset><legend>1 · {esc(tx["about"])}</legend>{text("name")}{text("contact")}</fieldset>
<fieldset><legend>2 · {esc(tx["probe"])}</legend>
<details class="guide"><summary>{esc(tx["guide"])}</summary>
<p>{esc(tx["guide_text"])}</p><strong>{esc(tx["sample"])}</strong>
<p>{esc(tx["sample_text"])}</p><p>{esc(tx["safety"])}</p></details>
{text("org")}{text("adult_role")}{text("title")}{text("what_to_do")}{text("success")}
</fieldset>
<fieldset><legend>3 · {esc(tx["setup"])}</legend>
{select("interest")}{select("format")}{select("duration_hours")}
<div class="row">{select("min_grade")}{select("max_grade")}</div>
<div class="row places">{select("district")}{select("capacity")}</div>
<details{opened}><summary>{esc(tx["optional"])}</summary>
<strong>{esc(tx["extra"])}</strong>{extras}{text("question")}{text("where")}</details>
</fieldset>
<p class="muted small">{esc(tx["privacy"])}</p>
<label class="check"><input type="checkbox" id="consent" name="consent" value="1" required{checked}{error_attrs("consent", consent)}>
{esc(tx["consent"])}</label>{error_hint("consent", consent)}
<button class="btn wide" type="submit"{" disabled" if preview else ""}>{esc(tx["send"])}</button>
</form>"""
    return page(tx["title"], body, lang, extra_css=CSS)


def next_steps(lang: str, link: str = "") -> str:
    tx = T[lang]
    body = (brand(lang) + f'<p role="status" class="ok">{esc(tx["thanks"])}</p>'
            f'<section class="card"><h1>{esc(tx["next"])}</h1><p>{esc(tx["review"])}</p>')
    if link:
        body += (f'<a class="btn wide" href="{esc(link)}" rel="noreferrer noopener">{esc(tx["tg_btn"])}</a>'
                 f'<p>{esc(tx["tg"])}</p><p class="muted small">{esc(tx["private"])}</p>')
    else:
        body += f'<p>{esc(tx["no_tg"])}</p>'
    return page(tx["next"], body + "</section>", lang)


def register(app, catalog, notifier, settings, limiter):
    def lang_of(v):
        return v if v in T else "ru"

    def preview_note(lang):
        return ("Алдын ала қарау. Нақты деректерді енгізбеңіз. Сауалнама жіберілмейді." if lang == "kk" else
                "Предпросмотр. Не вводите реальные данные. Отправка анкеты отключена.")

    @app.get("/partner", response_class=HTMLResponse)
    def partner_form(lang: str = "ru", ref: str = ""):
        ref = ref[:20]
        lang = lang_of(lang)
        return render_form(lang, ref=ref, relay=bool(catalog.adult_by_ref(ref)), preview=settings.preview,
                           error=preview_note(lang) if settings.preview else None)

    @app.post("/partner", response_class=HTMLResponse)
    async def partner_submit(request: Request, lang: str = "ru"):
        lang = lang_of(lang)
        if settings.preview:
            return HTMLResponse(page(T[lang]["title"], preview_note(lang), lang), status_code=403)
        tx = T[lang]
        f = Form(await request.body())
        if f.get("website"):  # Ловушка для ботов.
            return HTMLResponse(next_steps(lang))
        ref = f.get("ref", maxlen=20)
        inviter = catalog.adult_by_ref(ref)
        for name, default in DEFAULTS.items():
            f.data.setdefault(name, [default])
        values = {**f.as_dict(), "consent": f.flag("consent")}

        def form_again(code=400, error=None, errors=None):
            return HTMLResponse(render_form(lang, values, error, ref=ref, relay=bool(inviter), errors=errors),
                                status_code=code)

        if not limiter.allow("partner:" + client_ip(request, settings)):
            return form_again(429, tx["too_many"])
        errors = form_errors(f, lang)
        if errors:
            return form_again(errors=errors)

        probe = probe_from_form(f, langs=(lang,))
        probe["skills"] = []  # Разметку навыков добавляет только команда при проверке.
        if not probe[lang]["adult_role"]:
            probe[lang]["adult_role"] = tx["default_role"]
        # Выполняем общие проверки до записи наставника, чтобы не оставлять анкеты без пробы.
        try:
            validate_probe(probe)
        except ProbeDataError:
            return form_again(error=tx["check"])
        name, contact = f.get("name"), f.get("contact")
        adult_id = catalog.create_adult(name, lang, contact_note=contact, consent=True,
                                        referred_by=inviter["id"] if inviter else None)
        probe_id = catalog.save_probe(probe, adult_id, "pending", is_test=False, source="partner")
        relay_note = f" (эстафета от {inviter['name']})" if inviter else ""
        notifier.notify_team(f"Новая анкета партнёра{relay_note} — «{probe[lang]['title']}» от {name}. "
                             f"Проверьте в админке {settings.public_base_url}/admin/probes/{probe_id}")
        link = ""
        if settings.telegram_bot_username and settings.telegram_bot_token and settings.telegram_webhook_secret:
            adult = catalog.get_adult(adult_id)
            link = f"https://t.me/{settings.telegram_bot_username}?start={adult['link_code']}"
        return HTMLResponse(next_steps(lang, link))
