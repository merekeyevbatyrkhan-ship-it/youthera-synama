"""Админка команды /admin: пробы, взрослые, журнал контактов, метрика, Telegram.

Вход по ADMIN_TOKEN → cookie (HttpOnly, SameSite=Strict — защищает и от CSRF).
Серверный HTML работает без JS, скрипт нужен только для копирования одним нажатием.
"""
import hashlib
import hmac
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from . import bot
from .config import client_ip
from .contacts import ContactError, TRANSITIONS, contains_personal_data
from .forms import Form, choice_lists, probe_from_form
from .layout import esc, field, options, oral_time, page
from .probes import TEXT_FIELDS, ProbeDataError

COOKIE = "synama_admin"
STATUS_RU = {"pending": "на проверке", "active": "активна", "hidden": "скрыта"}
TEXT_LABELS = {"title": "Название", "what_to_do": "Что сделать", "success": "Что считается успехом",
               "question": "Вопрос взрослому", "adult_role": "Роль взрослого", "org": "Организация",
               "where": "Где и когда"}


def cookie_value(admin_token: str) -> str:
    return hmac.new(admin_token.encode(), b"synama-admin-session", hashlib.sha256).hexdigest()


def is_admin(request: Request, admin_token: str) -> bool:
    if not admin_token:
        return False
    header = request.headers.get("x-admin-token", "")
    if header and secrets.compare_digest(header.encode(), admin_token.encode()):
        return True
    return secrets.compare_digest(request.cookies.get(COOKIE, "").encode(), cookie_value(admin_token).encode())


def nav() -> str:
    return ('<div class="top noprint"><b class="mark"><img src="/icon.svg" alt="" width="30" height="30">Сынама · админка</b><nav><a href="/admin">Сводка</a><a href="/admin/probes">Пробы</a>'
            '<a href="/admin/adults">Взрослые</a><a href="/admin/contacts">Журнал</a>'
            '<a href="/admin/jury">Для жюри</a><a href="/admin/logout">Выйти</a></nav></div>')


EVENTS = {
    "requested": "Заявка создана", "confirmed": "Подтверждено", "declined": "Отказ",
    "completed": "Проба прошла", "not_completed": "Не состоялась", "repeat_invited": "Пригласили снова",
    "cancelled": "Отменено", "forwarded": "Переслано вручную", "demo": "Отмечено как демо",
    "delivery_failed": "Уведомление не доставлено", "erased": "Данные удалены",
}
ACTORS = {"student": "школьник", "adult": "наставник", "admin": "команда", "system": "система"}
ADMIN_STYLE = """
.btn[hidden]{display:none}
.top nav{display:flex;flex-wrap:wrap;gap:3px;padding:4px;background:white;border:1px solid var(--line);border-radius:14px}
.top nav a{margin:0;text-decoration:none;padding:9px 12px;font-size:15px}
.top nav a:hover,.top nav a:focus-visible{background:var(--brand-soft);border-radius:10px}
.task .tag{margin-right:8px}
@media(max-width:520px){
  .top nav{display:grid;grid-template-columns:repeat(3,1fr);width:100%}
  .top nav a{text-align:center;padding:11px 2px;font-size:14px}
  .mark{font-size:18px}
}
.task{padding:12px 0}.task+.task{border-top:1px solid var(--line)}
.task textarea{margin-top:8px}.task a{display:inline-block;min-height:44px;padding:10px 0}
.card:target{outline:3px solid var(--brand);scroll-margin-top:12px}
.card .btn{margin-top:8px}
.probes{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px}
.probes .card{margin:0}.probes h2{font-size:18px}
.card summary{line-height:1.45}
.history{padding-left:20px}.history li{margin-bottom:6px}
@media print{.card{break-inside:avoid}}
"""
COPY_SCRIPT = '<script src="/admin/copy.js" defer></script>'


def valid_note(note: str | None) -> bool:
    text = (note or "").strip()
    return 3 <= len(text) <= 300 and not contains_personal_data(text)


def event(c: dict, status: str):
    return next((e for e in reversed(c["events"]) if e["status"] == status), None)


def confirmation_source(c: dict) -> str:
    confirmation = event(c, "confirmed")
    if not confirmation:
        return ""
    if confirmation["actor"] == "admin":
        return "Команда по доказательству"
    if confirmation["actor"] != "adult":
        return "Источник не указан"
    channel = "Telegram" if c["notify_channel"] == "telegram" else "вручную"
    return f"Страница наставника · {channel}"


def real_contact(c, adults):
    # Тот же фильтр, что в ContactService.metrics. Берём взрослого на момент заявки.
    adult = adults.get(c["adult_id"])
    return (not c["is_test_probe"] and not c["is_demo"] and adult is not None
            and adult["is_test"] == 0 and bool(adult["consent_at"]))


def date_label(iso: str) -> str:
    return oral_time(iso).strftime("%d.%m.%Y %H:%M")


def title_of(probe: dict) -> str:
    return esc((probe.get("ru") or probe.get("kk") or {}).get("title") or probe["id"])


def copy_control(text, label: str) -> str:
    # Текст доступен для ручного выделения и без JS или разрешения на буфер обмена.
    return f"""<div><textarea aria-label="{label}" rows="3" readonly>{esc(text)}</textarea>
<button class="btn s sec" type="button" data-copy hidden>{label}</button>
<span class="small" role="status"></span></div>"""


def manual_form(c: dict) -> str:
    if c["notify_channel"] != "manual" or c["status"] != "requested":
        return ""
    if not c["adult_message"]:
        return '<p class="err">Не удалось подготовить сообщение. Проверьте пробу.</p>'
    return f"""{copy_control(c["adult_message"], "Скопировать сообщение")}
<form action="/admin/contacts/{c["id"]}/forwarded" method="post">
<label>Заметка о пересылке <span class="hint">Необязательно. Без телефона, почты и ссылок.</span>
<input name="note" placeholder="WhatsApp 13.12 15:40" maxlength="300"></label>
<button class="btn s">Я переслал(а) взрослому</button></form>"""


def webhook_ready(settings) -> bool:
    return bool(settings.telegram_bot_token.strip() and settings.telegram_webhook_secret.strip()
                and settings.public_base_url.startswith("https://"))


def queue(contacts, probes, adults, settings) -> str:
    now = datetime.now(timezone.utc)
    tasks, warnings = [], []
    names, recent = Counter(), Counter()
    for c in contacts:
        if real_contact(c, adults):
            if c["nickname"] != "—":
                names[c["probe_id"], c["nickname"].casefold()] += 1
            if now - oral_time(c["created_at"]) <= timedelta(minutes=10):
                recent[c["probe_id"]] += 1
    for c in reversed(contacts):
        cid, pid = c["id"], c["probe_id"]
        title = title_of(probes.get(pid, {"id": pid}))
        label = " · демо" if c["is_demo"] else " · тест" if c["is_test_probe"] else ""
        link = f'<a href="/admin/contacts#contact-{cid}">№{cid} · {title}{label}</a>'
        if real_contact(c, adults) and names[pid, c["nickname"].casefold()] > 1:
            warnings.append(f"Повторяется ник · {link}")
        if c["status"] == "requested":
            if c["notify_channel"] == "manual" and not event(c, "forwarded"):
                adult = adults.get(c["adult_id"])
                name = esc(adult["name"]) if adult else ""
                issue = '<p class="err">Уведомление не доставлено</p>' if event(c, "delivery_failed") else ""
                tasks.append(f'<b>Переслать вручную · {name}</b> {link} {issue}{manual_form(c)}')
            elif c["notify_channel"] == "pending":
                tasks.append(f"<b>Проверить доставку</b> {link}")
            if now - oral_time(c["created_at"]) > timedelta(hours=24):
                tasks.append(f"<b>Без ответа больше суток</b> · Напомнить наставнику {link}")
        if c["status"] == "confirmed":
            accepted = event(c, "confirmed")
            if accepted and now - oral_time(accepted["at"]) > timedelta(days=2):
                tasks.append(f"<b>Уточнить итог</b> · С подтверждения прошло больше двух дней {link}")
    for pid, count in recent.items():
        if count > 3:
            noun = "заявки" if count == 4 else "заявок"
            warnings.append(f"{count} {noun} за 10 минут · {title_of(probes.get(pid, {'id': pid}))}")
    for p in probes.values():
        if p["status"] == "pending":
            tasks.append(f'<b>Проверить анкету</b> <a href="/admin/probes/{esc(p["id"])}">{title_of(p)}</a>')
    for a in adults.values():
        if not a["is_test"] and a["consent_at"] and not a["telegram_chat_id"]:
            tasks.append(f'<b>Подключить Telegram</b> <a href="/admin/adults#{esc(a["id"])}">{esc(a["name"])}</a>')
    if not settings.telegram_team_chat_id.strip():
        warnings.append("Чат команды не задан. Отправьте боту /id в чате и укажите номер в TELEGRAM_TEAM_CHAT_ID.")
    if not settings.telegram_bot_token.strip():
        warnings.append("Задайте TELEGRAM_BOT_TOKEN. Сейчас нужна ручная пересылка.")
    if not settings.telegram_bot_username.strip():
        warnings.append("Для ссылок на бота задайте TELEGRAM_BOT_USERNAME.")
    if not settings.telegram_webhook_secret.strip():
        warnings.append("Вебхук отключён. Нужен TELEGRAM_WEBHOOK_SECRET.")
    if not settings.public_base_url.startswith("https://"):
        warnings.append("Для вебхука нужен публичный адрес HTTPS в PUBLIC_BASE_URL.")
    if not any(p["adult_confirmed"] and not p["is_test"] for p in probes.values()):
        warnings.append('Нет активных реальных проб. <a href="/partner">Анкета для наставника</a>')
    content = "".join(f'<div class="task">{task}</div>' for task in tasks)
    notices = "".join(f"<li>{warning}</li>" for warning in warnings)
    return ((content or '<p class="ok">Всё сделано. Новых задач нет.</p>') +
            (f'<aside class="note"><b>Проверьте</b><ul>{notices}</ul></aside>' if notices else ""))


def register(app, catalog, service, notifier, settings, limiter):
    def guard(request: Request):
        if not is_admin(request, settings.admin_token):
            return RedirectResponse("/admin/login", status_code=303)
        return None

    def bot_link(code: str) -> str | None:
        return f"https://t.me/{settings.telegram_bot_username}?start={code}" if settings.telegram_bot_username else None

    # ---------- вход ----------
    @app.get("/admin/login", response_class=HTMLResponse)
    def login_form(error: int = 0):
        if not settings.admin_token:
            return page("Админка", '<p class="err">Админка выключена: задайте переменную ADMIN_TOKEN.</p>')
        err = '<p class="err">Неверный токен.</p>' if error else ""
        return page("Вход", f"""<h1>Вход для команды</h1>{err}<form method="post" class="card">
{field("token", "Токен администратора", kind="password", required=True)}
<button class="btn wide">Войти</button></form>""")

    @app.post("/admin/login")
    async def login(request: Request):
        ip = client_ip(request, settings)
        token = Form(await request.body()).get("token")
        if not settings.admin_token or not limiter.allow("login:" + ip) or \
                not secrets.compare_digest(token.encode(), settings.admin_token.encode()):
            return RedirectResponse("/admin/login?error=1", status_code=303)
        resp = RedirectResponse("/admin", status_code=303)
        resp.set_cookie(COOKIE, cookie_value(settings.admin_token), httponly=True, samesite="strict",
                        secure=request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https",
                        max_age=7 * 24 * 3600)
        return resp

    @app.get("/admin/logout")
    def logout():
        resp = RedirectResponse("/admin/login", status_code=303)
        resp.delete_cookie(COOKIE)
        return resp

    @app.get("/admin/copy.js", include_in_schema=False)
    def clipboard_script(request: Request):
        if (r := guard(request)):
            return r
        return Response("""document.querySelectorAll('[data-copy]').forEach(function (button) {
  button.hidden = false;
  button.addEventListener('click', async function () {
    const field = button.previousElementSibling;
    const status = button.nextElementSibling;
    try {
      await navigator.clipboard.writeText(field.value);
      status.textContent = 'Скопировано';
    } catch {
      field.focus();
      field.select();
      status.textContent = 'Выделено. Нажмите «Копировать» в меню телефона.';
    }
  });
});""", media_type="text/javascript")

    # ---------- сводка ----------
    @app.get("/admin", response_class=HTMLResponse)
    def dashboard(request: Request, msg: str = ""):
        if (r := guard(request)):
            return r
        m = service.metrics()
        real, everything = m["real"], m["all_including_test"]
        probes = {p["id"]: p for p in catalog.list_all()}
        adults = {a["id"]: a for a in catalog.list_adults()}
        contacts = service.admin_list()
        relay_adults = sum(bool(a["referred_by"]) for a in adults.values())
        demos = sum(c["is_demo"] and not c["is_test_probe"] for c in contacts)
        erased = sum(1 for c in contacts if c["nickname"] == "—" and real_contact(c, adults)
                     and event(c, "confirmed"))
        tasks = queue(contacts, probes, adults, settings)
        webhook = ""
        if webhook_ready(settings):
            webhook = """<form method="post" action="/admin/telegram/webhook">
<p class="small muted">Настройки заполнены. Если бот не отвечает на /start, проверьте подключение вебхука.</p>
<button class="btn s sec">Подключить вебхук бота</button></form>"""
        feedback = {"connected": '<p class="ok">Вебхук подключён.</p>',
                    "failed": '<p class="err">Не удалось подключить вебхук. Проверьте настройки.</p>'}
        body = f"""{nav()}{feedback.get(msg, "")}
<h1>Что сделать сейчас</h1>
<section class="card">{tasks}</section>
<h2>Подтверждённые контакты</h2>
<p class="muted">Старт с нуля. Цель за 72 часа — три контакта с участием трёх школьников и двух наставников.
В зачёт идут реальные заявки к наставникам с действующим согласием.</p>
<div class="stats">
<div class="stat"><b>{real["confirmed"]} / 3</b>подтверждено</div>
<div class="stat"><b>{real["unique_students_confirmed"]} / 3</b>школьников</div>
<div class="stat"><b>{real["unique_adults_confirmed"]} / 2</b>наставников</div>
</div>
<p class="small muted">Число школьников оцениваем по сочетанию ника и класса. Обезличено после подтверждения: {erased}. Демо-заявок к реальным пробам: {demos}.</p>
<p><a class="btn" href="/admin/jury">Отчёт для жюри</a> <a class="btn sec" href="/admin/contacts">Открыть журнал</a></p>
<h2>Реальные заявки</h2><div class="stats">
<div class="stat"><b>{real["requests"]}</b>заявок</div>
<div class="stat"><b>{real["completed"]}</b>проб пройдено</div>
<div class="stat"><b>{real["repeat_invited"]}</b>пригласили снова</div>
<div class="stat"><b>{m["passports"]["real"]}</b>записей в паспорте</div></div>
<details class="card"><summary>Все заявки, включая тестовые и демо</summary>
<p>Запросов {everything["requests"]}, подтверждено {everything["confirmed"]}, записей в паспорте {m["passports"]["issued"]}.</p>
<p>Через Telegram {m["by_channel"]["telegram"]}, вручную {m["by_channel"]["manual"]}.
По QR-плакатам подано {m["by_source"]["qr"]} заявок.
{relay_adults} взрослых пришли по эстафете.</p>
<a href="/api/admin/contacts.csv">Скачать полный журнал CSV</a></details>
<h2>Подключение наставников</h2>
<p><a href="/partner">Анкета для наставника</a> · <a href="/admin/adults">Проверить Telegram</a></p>
{webhook}{COPY_SCRIPT}"""
        return page("Сводка", body, wide=True, extra_css=ADMIN_STYLE)

    @app.get("/admin/jury", response_class=HTMLResponse)
    def jury(request: Request):
        if (r := guard(request)):
            return r
        adults = {a["id"]: a for a in catalog.list_adults()}
        titles = {p["id"]: title_of(p) for p in catalog.list_all()}
        cards = []
        for c in service.admin_list():
            confirmation = event(c, "confirmed")
            if not confirmation or not real_contact(c, adults):
                continue
            # Показываем только перечисленные поля. Даже ссылки на паспорта раскрывают ники.
            title = titles.get(c["probe_id"], "Проба без названия")
            if contains_personal_data(title):
                title = "Название скрыто для защиты контактов"
            passport = "Паспорт выдан" if c["passport_url"] else "Паспорта нет"
            cards.append(f"""<article class="card"><h2>{title}</h2>
<p>{date_label(confirmation["at"])} · {c["grade"]} класс</p>
<p>{confirmation_source(c)} · {passport}</p></article>""")
        body = f"""{nav()}<h1>Подтверждённые контакты · {len(cards)}</h1>
<p>Уральск · время UTC+5. Только реальные подтверждения при действующем согласии наставника.</p>
{"".join(cards) or '<p class="note">Подтверждённых контактов пока нет.</p>'}"""
        return page("Для жюри", body, wide=True, extra_css=ADMIN_STYLE)

    @app.post("/admin/telegram/webhook")
    def connect_webhook(request: Request):
        if (r := guard(request)):
            return r
        if not webhook_ready(settings):
            return RedirectResponse("/admin?msg=failed", status_code=303)
        secret = settings.telegram_webhook_secret
        res = bot.set_webhook(settings.telegram_bot_token, f"{settings.public_base_url}/api/telegram/webhook/{secret}", secret)
        ok = bool(res and res.get("ok"))
        return RedirectResponse("/admin?msg=" + ("connected" if ok else "failed"), status_code=303)

    # ---------- пробы ----------
    @app.get("/admin/probes", response_class=HTMLResponse)
    def probes_list(request: Request, err: str = ""):
        if (r := guard(request)):
            return r
        load = service.active_load()
        adults = {a["id"]: a for a in catalog.list_adults()}
        rows = []
        for p in catalog.list_all():
            title = (p.get("ru") or p.get("kk") or {}).get("title", "")
            a = adults.get(p["adult_id"])
            actions = "".join(
                (f'<a class="btn s {cls}" href="/poster/{esc(p["id"])}" target="_blank">{lbl}</a>' if act == "poster" else
                 f'<form method="post" action="/admin/probes/{esc(p["id"])}/action"><input type="hidden" name="action" value="{act}">'
                 f'<button class="btn s {cls}">{lbl}</button></form>')
                for act, lbl, cls, show in [
                    ("poster", "Плакат QR", "sec", p["status"] == "active"),
                    ("activate", "Включить", "", p["status"] != "active"),
                    ("hide", "Скрыть", "sec", p["status"] != "hidden"),
                    ("real", "Отметить реальной", "sec", p["is_test"] and a and not a["is_test"] and a["consent_at"]),
                    ("test", "Отметить тестовой", "sec", not p["is_test"]),
                ] if show)
            rows.append(f"""<article class="card"><h2><a href="/admin/probes/{esc(p["id"])}">{esc(title)}</a></h2>
<p><span class="tag {p["status"]}">{STATUS_RU[p["status"]]}</span> <span class="tag {"test" if p["is_test"] else "real"}">{"тест" if p["is_test"] else "реальная"}</span> · занято {load.get(p["id"], 0)} из {p["capacity"]}</p>
<p><a href="/admin/adults#{esc(p["adult_id"])}">{esc(a["name"] if a else p["adult_id"])}</a> · {"Telegram" if a and a["telegram_chat_id"] else "ручная пересылка"}</p>
<p class="small muted">{esc(p["id"])} · {esc(p["source"])}</p>
<div class="actions">{actions}</div></article>""")
        notice = ('<p class="err">Реальной может быть только проба реального взрослого, который дал согласие. '
                  'Сначала отметьте согласие в разделе «Взрослые».</p>' if err == "real" else "")
        body = f"""{nav()}<h1>Пробы</h1>{notice}<p><a class="btn" href="/admin/probes/new">+ Добавить пробу</a></p>
<p class="small muted">Школьники видят только активные пробы. Реальная проба — взрослый согласился и подтверждён командой.</p>
<div class="probes">{"".join(rows)}</div>"""
        return page("Пробы", body, wide=True, extra_css=ADMIN_STYLE)

    @app.post("/admin/probes/{probe_id}/action")
    async def probe_action(probe_id: str, request: Request):
        if (r := guard(request)):
            return r
        action = Form(await request.body()).get("action")
        try:
            if action == "activate":
                catalog.set_status(probe_id, "active")
            elif action == "hide":
                catalog.set_status(probe_id, "hidden")
            elif action in ("real", "test"):
                catalog.set_test(probe_id, action == "test")
        except ProbeDataError:
            return RedirectResponse("/admin/probes?err=real", status_code=303)
        return RedirectResponse("/admin/probes", status_code=303)

    def probe_form(p: dict | None, error: str | None = None) -> str:
        p = p or {}
        ch = choice_lists("ru")
        adults = [(a["id"], f'{a["name"]}{" (тест)" if a["is_test"] else ""}') for a in catalog.list_adults()]
        interests = p.get("interests") or ["hands"]
        extras = "".join(f'<label class="check"><input type="checkbox" name="interests_extra" value="{i}"'
                         f'{" checked" if i in interests[1:] else ""}> {esc(lbl)}</label>' for i, lbl in ch["interests"])
        lang_blocks = ""
        for lang, name in (("ru", "Русский"), ("kk", "Қазақша")):
            texts = p.get(lang) or {}
            lang_blocks += f"<fieldset><legend>{name}</legend>" + "".join(
                field(f"{lang}_{f}", TEXT_LABELS[f], texts.get(f), textarea=f in ("what_to_do", "success"), maxlength=400)
                for f in TEXT_FIELDS) + "</fieldset>"
        title = "Новая проба" if not p.get("id") else "Проба " + p["id"]
        no_adults = '<p class="note">Сначала добавьте взрослого в разделе «Взрослые».</p>' if not adults else ""
        review = ('<details class="card"><summary>Что проверить перед публикацией</summary>'
                  '<ul><li>Название описывает действие и результат.</li>'
                  '<li>Понятны 2–3 шага, итог и вопрос наставнику.</li>'
                  '<li>Указаны роль взрослого, время с подготовкой и безопасные условия.</li>'
                  '<li>В открытом тексте нет личных контактов и точного места встречи.</li></ul></details>')
        if p.get("status") == "pending":
            review += ('<aside class="note">Проверьте, что наставник дал согласие, не входит в команду и '
                      'не приходится родственником участнику. Уточните условия, безопасность места и способ связи.</aside>')
        return page(title, f"""{nav()}<h1>{esc(title)}</h1>{review}{f'<p class="err">{esc(error)}</p>' if error else ''}{no_adults}
<form method="post" action="/admin/probes/save" class="card"><input type="hidden" name="id" value="{esc(p.get("id", ""))}">
<label for="adult_id">Взрослый</label><select id="adult_id" name="adult_id">{options(adults, p.get("adult_id"))}</select>
<div class="row"><div><label for="status">Статус</label><select id="status" name="status">{options(list(STATUS_RU.items()), p.get("status", "pending"))}</select></div>
<div><label class="check" style="margin-top:38px"><input type="checkbox" name="is_test" value="1"{" checked" if p.get("is_test") else ""}> Тестовая проба</label></div></div>
<label for="interest">Главное направление</label><select id="interest" name="interest">{options(ch["interests"], interests[0])}</select>
<label>Ещё подходит для</label>{extras}
<div class="row"><div><label for="format">Формат</label><select id="format" name="format">{options(ch["formats"], p.get("format", "task"))}</select></div>
<div><label for="duration_hours">Длительность</label><select id="duration_hours" name="duration_hours">{options(ch["durations"], p.get("duration_hours", 2))}</select></div></div>
<div class="row"><div><label for="min_grade">Класс с</label><select id="min_grade" name="min_grade">{options(ch["grades"], p.get("min_grade", 8))}</select></div>
<div><label for="max_grade">по</label><select id="max_grade" name="max_grade">{options(ch["grades"], p.get("max_grade", 11))}</select></div></div>
<div class="row"><div><label for="capacity">Мест одновременно</label><select id="capacity" name="capacity">{options([(str(n), str(n)) for n in range(1, 21)], p.get("capacity", 2))}</select></div>
<div><label for="district">Район</label><select id="district" name="district">{options(ch["districts"], p.get("district", "center"))}</select></div></div>
{field("skills", "Навыки (через запятую)", ", ".join(p.get("skills", [])), "Для рекомендаций «похожее»: web, data, food…")}
{lang_blocks}<p class="small muted">Достаточно заполнить один язык полностью — второй покажется из него, пока нет перевода.</p>
<button class="btn wide">Сохранить</button></form>""", wide=False)

    @app.get("/admin/probes/new", response_class=HTMLResponse)
    def probe_new(request: Request):
        if (r := guard(request)):
            return r
        return probe_form(None)

    @app.get("/admin/probes/{probe_id}", response_class=HTMLResponse)
    def probe_edit(probe_id: str, request: Request):
        if (r := guard(request)):
            return r
        p = catalog.get(probe_id)
        if not p:
            return RedirectResponse("/admin/probes", status_code=303)
        return probe_form(p)

    @app.post("/admin/probes/save")
    async def probe_save(request: Request):
        if (r := guard(request)):
            return r
        f = Form(await request.body())
        p = probe_from_form(f)
        try:
            catalog.save_probe(p, f.get("adult_id"), f.get("status"), is_test=f.flag("is_test"),
                               probe_id=f.get("id") or None)
        except ProbeDataError as exc:
            return HTMLResponse(probe_form({**p, "id": f.get("id"), "adult_id": f.get("adult_id"),
                                            "status": f.get("status"), "is_test": f.flag("is_test")},
                                           f"Не сохранено: {exc}"), status_code=400)
        return RedirectResponse("/admin/probes", status_code=303)

    # ---------- взрослые ----------
    def telegram_panel(adult) -> str:
        if not adult["consent_at"]:
            return '<p class="muted">Для подключения нужно согласие наставника.</p>'
        if adult["telegram_chat_id"]:
            return ('<p class="ok">Telegram · ✅ подключён</p>'
                    '<p class="small muted">Для смены чата очистите его номер и сохраните изменения. '
                    'После этого появится новая одноразовая ссылка.</p>')
        link = bot_link(adult["link_code"])
        if not link:
            return '<p class="note">Задайте TELEGRAM_BOT_USERNAME.</p>'
        template = ("Сәлеметсіз бе! Оқушылардың өтінімдерін Telegram арқылы алу үшін сілтемені ашып, "
                    "Start түймесін басыңыз. Бұл сілтемені ешкімге жібермеңіз."
                    if adult["lang"] == "kk" else
                    "Здравствуйте! Чтобы получать заявки школьников в Telegram, откройте ссылку и нажмите Start. "
                    "Ссылка одноразовая, пожалуйста, никому её не пересылайте.")
        return f"""<details><summary>Подключить Telegram</summary>
<p class="small muted">Передайте ссылку только этому наставнику. Она действует один раз.</p>
{copy_control(link, "Скопировать ссылку для подключения")}
<p>Готовое приглашение</p>{copy_control(template + " " + link, "Скопировать приглашение")}</details>"""

    @app.get("/admin/adults", response_class=HTMLResponse)
    def adults_page(request: Request):
        if (r := guard(request)):
            return r
        cards = []
        for a in catalog.list_adults():
            cards.append(f"""<article class="card" id="{esc(a["id"])}">
<h2>{esc(a["name"])} {"· тест" if a["is_test"] else ""}</h2>
<p class="small muted">Проб: {a["probes"]} · {f'эстафета от: {esc(a["referred_by_name"])} · ' if a["referred_by_name"] else ''}пригласил коллег: {a["invited"]}</p>
<p>{esc(a["contact_note"])}</p>{telegram_panel(a)}
<details><summary>Изменить данные и согласие</summary>
<form method="post" action="/admin/adults/save"><input type="hidden" name="id" value="{esc(a["id"])}">
<div class="row"><label>Имя<input type="text" name="name" value="{esc(a["name"])}" maxlength="60" required></label>
<label>Контакт для команды<input type="text" name="contact_note" value="{esc(a["contact_note"])}" maxlength="100"></label></div>
<div class="row"><label>Язык<select name="lang">{options([("ru", "русский"), ("kk", "қазақша")], a["lang"])}</select></label>
<label>Номер чата Telegram<input type="text" name="telegram_chat_id" value="{esc(a["telegram_chat_id"])}" maxlength="30"></label></div>
<label class="check"><input type="checkbox" name="consent" value="1"{" checked" if a["consent_at"] else ""}> Согласие получено {esc((a["consent_at"] or "")[:10])}</label>
<p class="small muted">При отзыве согласия пробы будут скрыты, открытые заявки отменены, прежние подтверждения исключены из метрики.</p>
<button class="btn s">Сохранить</button></form></details></article>""")
        body = f"""{nav()}<h1>Взрослые</h1>
<p class="small muted">Контакты видит только команда. До публикации проверьте согласие и убедитесь, что наставник не входит в команду и не приходится родственником участнику.</p>
<details class="card"><summary>Добавить взрослого</summary>
<form method="post" action="/admin/adults/save">
<div class="row"><div>{field("name", "Как обращаться", required=True, maxlength=60)}</div><div>{field("contact_note", "Контакт для команды", maxlength=100)}</div></div>
<label for="lang">Язык</label><select id="lang" name="lang">{options([("ru", "русский"), ("kk", "қазақша")], "ru")}</select>
<label class="check"><input type="checkbox" name="consent" value="1"> Взрослый дал согласие на запросы от школьников</label>
<button class="btn">Добавить</button></form></details>{"".join(cards)}{COPY_SCRIPT}"""
        return page("Взрослые", body, wide=True, extra_css=ADMIN_STYLE)

    @app.post("/admin/adults/save")
    async def adult_save(request: Request):
        if (r := guard(request)):
            return r
        f = Form(await request.body())
        name = f.get("name", maxlen=60)
        if len(name) >= 2:
            if f.get("id"):
                catalog.update_adult(f.get("id"), name, f.get("lang"), f.get("contact_note", maxlen=100),
                                     f.get("telegram_chat_id", maxlen=30), f.flag("consent"))
            else:
                catalog.create_adult(name, f.get("lang"), contact_note=f.get("contact_note", maxlen=100) or None,
                                     consent=f.flag("consent"))
        return RedirectResponse("/admin/adults", status_code=303)

    # ---------- журнал контактов ----------
    def contact_actions(c: dict) -> str:
        cid = c["id"]
        actions = ""
        choices = [(key, EVENTS[key]) for key in TRANSITIONS.get(c["status"], {}) if key != "cancelled"]
        if choices and c["nickname"] != "—":
            actions += f"""<details><summary>Записать ответ наставника</summary>
<form method="post" action="/admin/contacts/{cid}/status">
<label>Ответ<select name="status" required>{options([("", "Выберите ответ")] + choices, "")}</select></label>
<label>Доказательство <span class="hint">От 3 до 300 символов, без телефона, почты и ссылок.</span>
<input name="note" placeholder="Скрин переписки от 13.12 у капитана" minlength="3" maxlength="300" required></label>
<button class="btn s">Записать</button></form></details>"""
        if not c["is_demo"] and not c["is_test_probe"]:
            actions += f"""<details><summary>Отметить как демо</summary>
<form method="post" action="/admin/contacts/{cid}/demo">
<p class="note">Заявка останется в журнале и навсегда выйдет из метрики. Отменить пометку нельзя.</p>
<label>Причина<input name="note" placeholder="Репетиция команды" minlength="3" maxlength="300" required></label>
<button class="btn s danger">Исключить из метрики</button></form></details>"""
        return actions

    @app.get("/admin/contacts", response_class=HTMLResponse)
    def contacts_page(request: Request, error: str = ""):
        if (r := guard(request)):
            return r
        titles = {p["id"]: title_of(p) for p in catalog.list_all()}
        adults = {a["id"]: a for a in catalog.list_adults()}
        cards = []
        for c in service.admin_list():
            history = []
            for e in c["events"]:
                note = "Согласие отозвано" if e["note"] == "consent_revoked" else esc(e["note"])
                history.append(f'<li>{date_label(e["at"])} · {esc(EVENTS.get(e["status"], e["status"]))} '
                               f'({esc(ACTORS.get(e["actor"], e["actor"]))}){" — " + note if note else ""}</li>')
            manual = manual_form(c)
            if manual:
                sent = event(c, "forwarded")
                badge = (f'<span class="tag">Переслано {date_label(sent["at"])}</span>' if sent else
                         '<span class="tag" style="color:var(--danger)">Не переслано</span>')
                manual = f'{badge}<details><summary>Переслать вручную</summary>{manual}</details>'
            evidence = ""
            confirmation = event(c, "confirmed")
            if confirmation:
                note = esc(confirmation["note"])
                evidence = (f'<p><b>Доказательство</b> · {confirmation_source(c)} · '
                            f'{date_label(confirmation["at"])}{" · " + note if note else ""}</p>')
            channel = {"telegram": "Telegram", "manual": "Вручную"}.get(c["notify_channel"], "Проверить доставку")
            kind = ("демо" if c["is_demo"] else "тест" if c["is_test_probe"] else
                    "реальная" if real_contact(c, adults) else "вне метрики")
            adult = adults.get(c["adult_id"])
            cards.append(f"""<article class="card" id="contact-{c["id"]}">
<h2>№{c["id"]} · {titles.get(c["probe_id"], esc(c["probe_id"]))}</h2>
<p><span class="tag {esc(c["status"])}">{esc(EVENTS.get(c["status"], c["status"]))}</span>
<span class="tag {"real" if kind == "реальная" else "test"}">{kind}</span> {channel}{" · QR" if c["source"] == "qr" else ""}</p>
<p>{esc(c["nickname"])}, {c["grade"]} кл. · {date_label(c["created_at"])}</p>
<p>Наставник · <a href="/admin/adults#{esc(c["adult_id"])}">{esc(adult["name"] if adult else c["adult_id"])}</a></p>
{manual}{evidence}
{f'<a href="{esc(c["passport_url"])}">Паспорт выдан</a>' if c["passport_url"] else ''}
<details><summary>История заявки</summary><ol class="small history">{"".join(history)}</ol></details>
{contact_actions(c)}</article>""")
        errors = {"note": "Укажите от 3 до 300 символов без контактов и ссылок.",
                  "status": "Действие недоступно. Проверьте текущий статус заявки."}
        err = f'<p class="err" role="alert">{errors[error]}</p>' if error in errors else ""
        body = f"""{nav()}<h1>Журнал контактов</h1>{err}
<p class="small muted">Время Уральска, UTC+5. Скриншоты храните отдельно. Перед показом закройте имена и номера.</p>
<p><a href="/admin/jury">Для жюри</a> · <a href="/api/admin/contacts.csv">Полный CSV для команды</a></p>
{"".join(cards) or '<p class="card">Заявок пока нет.</p>'}{COPY_SCRIPT}"""
        return page("Журнал", body, wide=True, extra_css=ADMIN_STYLE)

    def invalid_note():
        return RedirectResponse("/admin/contacts?error=note", status_code=303)

    def changed():
        return RedirectResponse("/admin/contacts?error=status", status_code=303)

    @app.post("/admin/contacts/{contact_id}/status")
    async def contact_status(contact_id: int, request: Request):
        if (r := guard(request)):
            return r
        f = Form(await request.body())
        note = f.get("note")
        if not valid_note(note):
            return invalid_note()
        try:
            service.transition(service.by_id(contact_id), f.get("status"), "admin", note=note)
        except ContactError:
            return changed()
        return RedirectResponse(f"/admin/contacts#contact-{contact_id}", status_code=303)

    @app.post("/admin/contacts/{contact_id}/forwarded")
    async def forwarded(contact_id: int, request: Request):
        if (r := guard(request)):
            return r
        note = Form(await request.body()).get("note")
        if note and not valid_note(note):
            return invalid_note()
        try:
            service.mark_forwarded(contact_id, note or None)
        except ContactError:
            return changed()
        return RedirectResponse(f"/admin/contacts#contact-{contact_id}", status_code=303)

    @app.post("/admin/contacts/{contact_id}/demo")
    async def mark_demo(contact_id: int, request: Request):
        if (r := guard(request)):
            return r
        note = Form(await request.body()).get("note")
        if not valid_note(note):
            return invalid_note()
        try:
            service.mark_demo(contact_id, note)
        except ContactError:
            return changed()
        return RedirectResponse(f"/admin/contacts#contact-{contact_id}", status_code=303)

    return is_admin
