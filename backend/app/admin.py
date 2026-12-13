"""Админка команды /admin: пробы, взрослые, журнал контактов, метрика, Telegram.

Вход по ADMIN_TOKEN → cookie (HttpOnly, SameSite=Strict — защищает и от CSRF).
Страницы — простой HTML без JS, чтобы работали и с телефона.
"""
import hashlib
import hmac
import secrets

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import bot
from .config import client_ip
from .contacts import ContactError
from .forms import Form, choice_lists, probe_from_form
from .i18n import t
from .layout import esc, field, options, page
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
    if header and secrets.compare_digest(header, admin_token):
        return True
    return secrets.compare_digest(request.cookies.get(COOKIE, ""), cookie_value(admin_token))


def nav() -> str:
    return ('<div class="top"><b>Сынама · админка</b><nav><a href="/admin">Сводка</a><a href="/admin/probes">Пробы</a>'
            '<a href="/admin/adults">Взрослые</a><a href="/admin/contacts">Журнал</a>'
            '<a href="/admin/logout">Выйти</a></nav></div>')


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
                not secrets.compare_digest(token, settings.admin_token):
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

    # ---------- сводка ----------
    @app.get("/admin", response_class=HTMLResponse)
    def dashboard(request: Request, msg: str = ""):
        if (r := guard(request)):
            return r
        m = service.metrics()
        real, everything = m["real"], m["all_including_test"]
        probes = catalog.list_all()
        pending = [p for p in probes if p["status"] == "pending"]
        active_real = sum(p["status"] == "active" and not p["is_test"] for p in probes)
        relay_adults = sum(bool(a["referred_by"]) for a in catalog.list_adults())
        tg = ("✅ бот настроен" + (f" (@{esc(settings.telegram_bot_username)})" if settings.telegram_bot_username else "")
              if settings.telegram_bot_token else "⚠️ TELEGRAM_BOT_TOKEN не задан — запросы взрослым пересылаются вручную")
        webhook_btn = ('<form method="post" action="/admin/telegram/webhook" class="inline">'
                       '<button class="btn s sec">Подключить вебхук бота</button></form>'
                       if settings.telegram_bot_token and settings.public_base_url.startswith("https://") else "")
        pend = "".join(f'<li><a href="/admin/probes/{esc(p["id"])}">{esc((p.get("ru") or p.get("kk") or {}).get("title"))}</a></li>'
                       for p in pending) or "<li class='muted'>нет</li>"
        body = f"""{nav()}{f'<p class="ok">{esc(msg)}</p>' if msg else ''}
<h1>Метрика: подтверждённые контакты</h1>
<p class="muted">Считаются только реальные пробы и не демо-заявки. Цель за 72 часа: 3 контакта, 3 школьника, 2 взрослых.</p>
<div class="stats">
<div class="stat"><b>{real["confirmed"]} / 3</b>подтверждено взрослыми</div>
<div class="stat"><b>{real["unique_students_confirmed"]} / 3</b>разных школьников</div>
<div class="stat"><b>{real["unique_adults_confirmed"]} / 2</b>разных взрослых</div>
<div class="stat"><b>{real["requests"]}</b>запросов к реальным пробам</div>
<div class="stat"><b>{real["completed"]}</b>проб пройдено</div>
<div class="stat"><b>{real["repeat_invited"]}</b>пригласили снова</div>
</div>
<h2>Что отличает «Сынаму»</h2>
<div class="stats">
<div class="stat"><b>{m["passports"]["real"]}</b>записей в «Паспорте проб» (реальные; всего {m["passports"]["issued"]})</div>
<div class="stat"><b>{m["by_source"]["qr"]}</b>заявок по QR-плакатам</div>
<div class="stat"><b>{relay_adults}</b>взрослых пришли по эстафете</div>
</div>
<p class="small muted">Вместе с тестовыми: запросов {everything["requests"]}, подтверждено {everything["confirmed"]}.
Каналы: Telegram {m["by_channel"]["telegram"]}, вручную {m["by_channel"]["manual"]}. <a href="/api/admin/contacts.csv">Скачать журнал CSV</a></p>
<h2>Пробы на проверке ({len(pending)})</h2><ul>{pend}</ul>
<p>Реальных активных проб: <b>{active_real}</b>. Анкета для взрослых: <a href="/partner">/partner</a> — отправьте ссылку наставникам.</p>
<h2>Telegram</h2><p>{tg} {webhook_btn}</p>"""
        return page("Сводка", body, wide=True)

    @app.post("/admin/telegram/webhook")
    def connect_webhook(request: Request):
        if (r := guard(request)):
            return r
        secret = settings.telegram_webhook_secret or "hook"
        res = bot.set_webhook(settings.telegram_bot_token, f"{settings.public_base_url}/api/telegram/webhook/{secret}", secret)
        ok = bool(res and res.get("ok"))
        return RedirectResponse("/admin?msg=" + ("Вебхук подключён" if ok else "Не удалось подключить вебхук"), status_code=303)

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
                    ("real", "Отметить реальной", "sec", p["is_test"]),
                    ("test", "Отметить тестовой", "sec", not p["is_test"]),
                ] if show)
            rows.append(f"""<tr><td><a href="/admin/probes/{esc(p["id"])}">{esc(title)}</a><br><span class="small muted">{esc(p["id"])} · {esc(p["source"])}</span></td>
<td>{esc(a["name"] if a else p["adult_id"])}<br><span class="small">{"TG ✅" if a and a["telegram_chat_id"] else "TG —"}</span></td>
<td><span class="tag {p["status"]}">{STATUS_RU[p["status"]]}</span> <span class="tag {"test" if p["is_test"] else "real"}">{"тест" if p["is_test"] else "реальная"}</span></td>
<td>{load.get(p["id"], 0)} / {p["capacity"]}</td><td class="actions">{actions}</td></tr>""")
        notice = ('<p class="err">Реальной может быть только проба реального взрослого, который дал согласие. '
                  'Сначала отметьте согласие в разделе «Взрослые».</p>' if err == "real" else "")
        body = f"""{nav()}<h1>Пробы</h1>{notice}<p><a class="btn" href="/admin/probes/new">+ Добавить пробу</a></p>
<p class="small muted">Школьники видят только активные пробы. Реальная проба — взрослый согласился и подтверждён командой.</p>
<div class="scroll"><table><tr><th>Проба</th><th>Взрослый</th><th>Статус</th><th>Занято мест</th><th>Действия</th></tr>{"".join(rows)}</table></div>"""
        return page("Пробы", body, wide=True)

    @app.post("/admin/probes/{probe_id}/action")
    async def probe_action(probe_id: str, request: Request):
        if (r := guard(request)):
            return r
        action = Form(await request.body()).get("action")
        if action == "activate":
            catalog.set_status(probe_id, "active")
        elif action == "hide":
            catalog.set_status(probe_id, "hidden")
        elif action in ("real", "test"):
            try:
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
        return page(title, f"""{nav()}<h1>{esc(title)}</h1>{f'<p class="err">{esc(error)}</p>' if error else ''}{no_adults}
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
    @app.get("/admin/adults", response_class=HTMLResponse)
    def adults_page(request: Request):
        if (r := guard(request)):
            return r
        rows = ""
        for a in catalog.list_adults():
            link = bot_link(a["link_code"])
            link_html = f'<a href="{esc(link)}">ссылка для Telegram</a>' if link else '<span class="muted">задайте TELEGRAM_BOT_USERNAME</span>'
            rows += f"""<tr><td><form method="post" action="/admin/adults/save"><input type="hidden" name="id" value="{esc(a["id"])}">
<input type="text" name="name" value="{esc(a["name"])}" maxlength="60" required>
<input type="text" name="contact_note" value="{esc(a["contact_note"])}" placeholder="контакт для команды" maxlength="100">
<div class="row"><select name="lang">{options([("ru", "русский"), ("kk", "қазақша")], a["lang"])}</select>
<input type="text" name="telegram_chat_id" value="{esc(a["telegram_chat_id"])}" placeholder="Telegram chat_id" maxlength="30"></div>
<label class="check"><input type="checkbox" name="consent" value="1"{" checked" if a["consent_at"] else ""}> Согласие получено {esc((a["consent_at"] or "")[:10])}</label>
<button class="btn s">Сохранить</button></form></td>
<td>{"тест" if a["is_test"] else "реальный"}<br>проб: {a["probes"]}<br>
{f'эстафета от: {esc(a["referred_by_name"])}<br>' if a["referred_by_name"] else ''}пригласил коллег: {a["invited"]}</td><td>{"✅ подключён" if a["telegram_chat_id"] else "—"}<br>{link_html}</td></tr>"""
        body = f"""{nav()}<h1>Взрослые</h1>
<p class="small muted">Данные взрослых видит только команда. Ссылку для Telegram отправьте взрослому: после нажатия «Start» запросы будут приходить ему автоматически.</p>
<form method="post" action="/admin/adults/save" class="card"><h2 style="margin-top:0">Добавить взрослого</h2>
<div class="row"><div>{field("name", "Как обращаться", required=True, maxlength=60)}</div><div>{field("contact_note", "Контакт для команды", maxlength=100)}</div></div>
<label for="lang">Язык</label><select id="lang" name="lang">{options([("ru", "русский"), ("kk", "қазақша")], "ru")}</select>
<label class="check"><input type="checkbox" name="consent" value="1"> Взрослый дал согласие на запросы от школьников</label>
<button class="btn">Добавить</button></form>
<div class="scroll"><table><tr><th>Взрослый</th><th>Тип</th><th>Telegram</th></tr>{rows}</table></div>"""
        return page("Взрослые", body, wide=True)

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
    @app.get("/admin/contacts", response_class=HTMLResponse)
    def contacts_page(request: Request, error: str = ""):
        if (r := guard(request)):
            return r
        rows = ""
        for c in service.admin_list():
            events = "<br>".join(f'{esc(e["at"][:16].replace("T", " "))} {esc(e["status"])} ({esc(e["actor"])})'
                                 + (f' — {esc(e["note"])}' if e["note"] else "") for e in c["events"])
            manual = ""
            if c["notify_channel"] == "manual" and c["status"] == "requested":
                manual = (f'<details><summary>Переслать вручную</summary><textarea readonly>{esc(c["adult_message"])}</textarea>'
                          f'</details>')
            rows += f"""<tr><td>#{c["id"]}<br>{esc(c["created_at"][:16].replace("T", " "))}</td>
<td>{esc(c["nickname"])}, {c["grade"]} кл.{" · демо" if c["is_demo"] else ""}</td>
<td>{esc(c["probe_id"])}<br><span class="tag {"test" if c["is_test_probe"] else "real"}">{"тест" if c["is_test_probe"] else "реальная"}</span></td>
<td><span class="tag {esc(c["status"])}">{esc(c["status"])}</span><br><span class="small">{esc(c["notify_channel"])}{" · QR" if c["source"] == "qr" else ""}</span>{manual}
{f'<br><a class="small" href="{esc(c["passport_url"])}">паспорт ✓</a>' if c["passport_url"] else ''}</td>
<td class="small">{events}</td>
<td><form method="post" action="/admin/contacts/{c["id"]}/status">
<select name="status">{options([("confirmed", "подтвердил"), ("declined", "отказал"), ("completed", "проба прошла"), ("not_completed", "не состоялась"), ("repeat_invited", "пригласил снова")], "confirmed")}</select>
<input type="text" name="note" placeholder="доказательство: скрин 13.12…" maxlength="300" required>
<button class="btn s">Записать</button></form></td></tr>"""
        err = f'<p class="err">{esc(error)}</p>' if error else ""
        body = f"""{nav()}<h1>Журнал контактов</h1>{err}
<p class="small muted">Если взрослый ответил не через ссылку (по телефону, в мессенджере), запишите статус и доказательство — без доказательства контакт не засчитывается. <a href="/api/admin/contacts.csv">CSV</a></p>
<div class="scroll"><table><tr><th>№</th><th>Школьник</th><th>Проба</th><th>Статус</th><th>История</th><th>Записать вручную</th></tr>{rows}</table></div>"""
        return page("Журнал", body, wide=True)

    @app.post("/admin/contacts/{contact_id}/status")
    async def contact_status(contact_id: int, request: Request):
        if (r := guard(request)):
            return r
        f = Form(await request.body())
        note = f.get("note", maxlen=300)
        if len(note) < 3:
            return RedirectResponse("/admin/contacts?error=Нужно доказательство (минимум 3 символа)", status_code=303)
        row = service.by_id(contact_id)
        try:
            service.transition(row, f.get("status"), "admin", note=note)
        except ContactError:
            return RedirectResponse("/admin/contacts?error=Такой переход статуса невозможен", status_code=303)
        return RedirectResponse("/admin/contacts", status_code=303)

    return is_admin
