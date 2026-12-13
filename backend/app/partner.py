"""Анкета партнёра /partner: местный взрослый сам предлагает пробу.

Проба попадает в статус pending и не видна школьникам, пока команда её не проверит
и не включит в админке. Это защищает несовершеннолетних от непроверенных предложений.
"""
from fastapi import Request
from fastapi.responses import HTMLResponse

from .config import client_ip
from .contacts import contains_personal_data
from .forms import Form, choice_lists, probe_from_form
from .layout import esc, field, options, page
from .probes import ProbeDataError

T = {
    "ru": {
        "title": "Стать наставником «Сынама»",
        "intro": "Предложите школьникам Уральска короткую пробу своей профессии: задачу на пару часов, визит с заданием "
                 "или 20-минутный разговор. Школьник отправит запрос, а вы подтвердите или откажетесь — без обязательств.",
        "switch": "Қазақша",
        "about_you": "О вас (видит только команда)",
        "name": "Как к вам обращаться", "name_hint": "Имя, например «Айгерим» или «Сергей Петрович»",
        "contact": "Как команде связаться с вами", "contact_hint": "Телефон или Telegram — только для команды, школьникам не показываем",
        "org": "Организация", "org_hint": "Где работаете: «Пекарня на Достык», «ИП Ахметов», «Школа №12»",
        "role": "Ваша роль", "role_hint": "Например: пекарь-технолог, программист, медсестра",
        "probe": "Проба",
        "interest": "Направление", "extra": "Ещё подходит для",
        "format": "Формат", "duration": "Сколько длится", "grades": "Для каких классов",
        "from": "с", "to": "по", "capacity": "Сколько школьников одновременно", "district": "Район",
        "p_title": "Название пробы", "p_title_hint": "Одной фразой: «Собрать букет по заказу и посчитать себестоимость»",
        "what": "Что школьник сделает", "what_hint": "1–2 предложения, конкретно",
        "success": "Что считается успехом", "success_hint": "Как школьник поймёт, что справился",
        "question": "Вопрос, который стоит вам задать (необязательно)",
        "where": "Где и когда (необязательно)", "where_hint": "Общее описание. Точное время напишете при подтверждении",
        "consent": "Я согласен(на), чтобы школьники 14–17 лет отправляли мне запросы через «Сынама». Проба проходит "
                   "днём, в организации или по видео; я не прошу у школьников личные данные.",
        "send": "Отправить на проверку",
        "need_consent": "Нужно согласие на условия пробы.",
        "check": "Проверьте поля: заполните все обязательные.",
        "too_many": "Слишком много анкет с этого устройства. Попробуйте через час.",
        "no_pd": "Не пишите телефоны и ссылки в описании пробы — только в поле «Как связаться».",
        "thanks": "Спасибо! Анкета отправлена. Команда проверит пробу и включит её — обычно в течение дня.",
        "tg": "Чтобы запросы школьников приходили вам в Telegram, откройте бота:",
        "tg_btn": "Подключить Telegram",
        "no_tg": "Пока запросы будет пересылать вам команда.",
        "relay": "Вас пригласил коллега, который уже провёл пробу для школьника. Спасибо, что продолжаете эстафету!",
    },
    "kk": {
        "title": "«Сынама» тәлімгері болу",
        "intro": "Орал оқушыларына мамандығыңыздың қысқа сынамасын ұсыныңыз: бірнеше сағаттық тапсырма, тапсырмасы бар "
                 "сапар немесе 20 минуттық әңгіме. Оқушы сұраныс жібереді, сіз растайсыз не бас тартасыз — міндеттемесіз.",
        "switch": "Русский",
        "about_you": "Сіз туралы (тек команда көреді)",
        "name": "Сізге қалай жүгінейік", "name_hint": "Атыңыз, мысалы «Айгерім» немесе «Серік аға»",
        "contact": "Команда сізбен қалай байланысады", "contact_hint": "Телефон не Telegram — тек команда үшін, оқушыларға көрсетпейміз",
        "org": "Ұйым", "org_hint": "Қайда жұмыс істейсіз: «Достық көшесіндегі наубайхана», «ЖК Ахметов», «№12 мектеп»",
        "role": "Сіздің рөліңіз", "role_hint": "Мысалы: наубайшы-технолог, бағдарламашы, мейірбике",
        "probe": "Сынама",
        "interest": "Бағыты", "extra": "Тағы сай келеді",
        "format": "Формат", "duration": "Ұзақтығы", "grades": "Қай сыныптарға",
        "from": "бастап", "to": "дейін", "capacity": "Бір уақытта неше оқушы", "district": "Аудан",
        "p_title": "Сынама атауы", "p_title_hint": "Бір сөйлеммен: «Тапсырыс бойынша гүл шоғын жинап, өзіндік құнын есептеу»",
        "what": "Оқушы не істейді", "what_hint": "1–2 сөйлем, нақты",
        "success": "Сәттілік неде", "success_hint": "Оқушы өзінің үлгергенін қалай түсінеді",
        "question": "Сізге қоюға тұрарлық сұрақ (міндетті емес)",
        "where": "Қайда және қашан (міндетті емес)", "where_hint": "Жалпы сипаттама. Нақты уақытты растағанда жазасыз",
        "consent": "Мен 14–17 жастағы оқушылардың «Сынама» арқылы маған сұраныс жіберуіне келісемін. Сынама күндіз, "
                   "ұйымда немесе бейне арқылы өтеді; мен оқушылардан жеке деректер сұрамаймын.",
        "send": "Тексеруге жіберу",
        "need_consent": "Сынама шарттарына келісім қажет.",
        "check": "Өрістерді тексеріңіз: міндетті өрістердің бәрін толтырыңыз.",
        "too_many": "Бұл құрылғыдан сауалнама тым көп. Бір сағаттан соң қайталаңыз.",
        "no_pd": "Сынама сипаттамасына телефон мен сілтеме жазбаңыз — тек «Қалай байланысады» өрісіне.",
        "thanks": "Рахмет! Сауалнама жіберілді. Команда сынаманы тексеріп, қосады — әдетте бір күн ішінде.",
        "tg": "Оқушылардың сұраныстары Telegram-ға келуі үшін ботты ашыңыз:",
        "tg_btn": "Telegram қосу",
        "no_tg": "Әзірге сұраныстарды сізге команда жібереді.",
        "relay": "Сізді оқушыға сынама өткізген әріптесіңіз шақырды. Эстафетаны жалғастырғаныңызға рахмет!",
    },
}


def render_form(lang: str, values: dict | None = None, error: str | None = None, ref: str = "", relay: bool = False) -> str:
    tx, v, ch = T[lang], values or {}, choice_lists(lang)
    other = "kk" if lang == "ru" else "ru"
    extra = v.get("interests_extra", [])
    extra = extra if isinstance(extra, list) else [extra]
    extras = "".join(f'<label class="check"><input type="checkbox" name="interests_extra" value="{i}"'
                     f'{" checked" if i in extra else ""}> {esc(lbl)}</label>' for i, lbl in ch["interests"])
    body = f"""
<div class="top"><b>Сынама · {"Орал" if lang == "kk" else "Уральск"}</b><a href="?lang={other}{"&ref=" + esc(ref) if ref else ""}">{esc(tx["switch"])}</a></div>
<h1>{esc(tx["title"])}</h1>{f'<p class="ok">{esc(tx["relay"])}</p>' if relay else ''}<p class="muted">{esc(tx["intro"])}</p>
{f'<p class="err">{esc(error)}</p>' if error else ''}
<form method="post" action="/partner?lang={lang}">
<input type="hidden" name="ref" value="{esc(ref)}">
<input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<fieldset><legend>{esc(tx["about_you"])}</legend>
{field("name", tx["name"], v.get("name"), tx["name_hint"], required=True, maxlength=60)}
{field("contact", tx["contact"], v.get("contact"), tx["contact_hint"], required=True, maxlength=100)}
{field(f"{lang}_org", tx["org"], v.get(f"{lang}_org"), tx["org_hint"], required=True, maxlength=100)}
{field(f"{lang}_adult_role", tx["role"], v.get(f"{lang}_adult_role"), tx["role_hint"], required=True, maxlength=80)}
</fieldset>
<fieldset><legend>{esc(tx["probe"])}</legend>
{field(f"{lang}_title", tx["p_title"], v.get(f"{lang}_title"), tx["p_title_hint"], required=True, maxlength=120)}
{field(f"{lang}_what_to_do", tx["what"], v.get(f"{lang}_what_to_do"), tx["what_hint"], textarea=True, required=True)}
{field(f"{lang}_success", tx["success"], v.get(f"{lang}_success"), tx["success_hint"], textarea=True, required=True)}
<label for="interest">{esc(tx["interest"])}</label><select id="interest" name="interest">{options(ch["interests"], v.get("interest", "hands"))}</select>
<label>{esc(tx["extra"])}</label>{extras}
<div class="row"><div><label for="format">{esc(tx["format"])}</label><select id="format" name="format">{options(ch["formats"], v.get("format", "task"))}</select></div>
<div><label for="duration_hours">{esc(tx["duration"])}</label><select id="duration_hours" name="duration_hours">{options(ch["durations"], v.get("duration_hours", "2"))}</select></div></div>
<div class="row"><div><label for="min_grade">{esc(tx["grades"])} — {esc(tx["from"])}</label><select id="min_grade" name="min_grade">{options(ch["grades"], v.get("min_grade", "8"))}</select></div>
<div><label for="max_grade">{esc(tx["to"])}</label><select id="max_grade" name="max_grade">{options(ch["grades"], v.get("max_grade", "11"))}</select></div></div>
<div class="row"><div><label for="capacity">{esc(tx["capacity"])}</label><select id="capacity" name="capacity">{options([(str(n), str(n)) for n in range(1, 11)], v.get("capacity", "2"))}</select></div>
<div><label for="district">{esc(tx["district"])}</label><select id="district" name="district">{options(ch["districts"], v.get("district", "center"))}</select></div></div>
{field(f"{lang}_question", tx["question"], v.get(f"{lang}_question"), maxlength=200)}
{field(f"{lang}_where", tx["where"], v.get(f"{lang}_where"), tx["where_hint"], maxlength=200)}
</fieldset>
<label class="check"><input type="checkbox" name="consent" value="1"{" checked" if v.get("consent") else ""}> {esc(tx["consent"])}</label>
<button class="btn wide" type="submit">{esc(tx["send"])}</button>
</form>"""
    return page(tx["title"], body, lang, noindex=False)


def register(app, catalog, notifier, settings, limiter):
    def lang_of(v):
        return v if v in T else "ru"

    @app.get("/partner", response_class=HTMLResponse)
    def partner_form(lang: str = "ru", ref: str = ""):
        ref = ref[:20]
        return render_form(lang_of(lang), ref=ref, relay=bool(catalog.adult_by_ref(ref)))

    @app.post("/partner", response_class=HTMLResponse)
    async def partner_submit(request: Request, lang: str = "ru"):
        lang = lang_of(lang)
        tx = T[lang]
        f = Form(await request.body())
        values = f.as_dict()
        ref = f.get("ref", maxlen=20)
        inviter = catalog.adult_by_ref(ref)

        def form_again(err: str, code: int):
            return HTMLResponse(render_form(lang, values, err, ref=ref, relay=bool(inviter)), status_code=code)
        if f.get("website"):  # ловушка для ботов: людям поле не видно
            return HTMLResponse(page(tx["title"], f'<p class="ok">{esc(tx["thanks"])}</p>', lang))
        ip = client_ip(request, settings)
        if not limiter.allow("partner:" + ip):
            return form_again(tx["too_many"], 429)
        if not f.flag("consent"):
            return form_again(tx["need_consent"], 400)
        name, contact = f.get("name", maxlen=60), f.get("contact", maxlen=100)
        probe = probe_from_form(f, langs=(lang,))
        texts = " ".join((probe.get(lang) or {}).values())
        if contains_personal_data(texts):
            return form_again(tx["no_pd"], 400)
        if len(name) < 2 or len(contact) < 3:
            return form_again(tx["check"], 400)
        adult_id = catalog.create_adult(name, lang, contact_note=contact, consent=True,
                                        referred_by=inviter["id"] if inviter else None)
        try:
            probe_id = catalog.save_probe(probe, adult_id, "pending", is_test=False, source="partner")
        except ProbeDataError:
            return form_again(tx["check"], 400)
        relay_note = f" (эстафета от {inviter['name']})" if inviter else ""
        notifier.notify_team(f"Новая анкета партнёра{relay_note}: «{(probe.get(lang) or {}).get('title')}» от {name}. "
                             f"Проверьте в админке: {settings.public_base_url}/admin/probes/{probe_id}")
        adult = catalog.get_adult(adult_id)
        if settings.telegram_bot_username:
            link = f"https://t.me/{settings.telegram_bot_username}?start={adult['link_code']}"
            tg = f'<p>{esc(tx["tg"])}</p><a class="btn wide" href="{esc(link)}">{esc(tx["tg_btn"])}</a>'
        else:
            tg = f'<p class="muted">{esc(tx["no_tg"])}</p>'
        return HTMLResponse(page(tx["title"], f'<h1>{esc(tx["title"])}</h1><p class="ok">{esc(tx["thanks"])}</p>{tg}', lang))
