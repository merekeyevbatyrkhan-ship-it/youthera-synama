"""HTTP API «Сынама».

Сценарий школьника (без регистрации):
  GET  /api/probes?interest=hands&grade=9&lang=kk     → 3 подобранные пробы
  POST /api/contacts                                    → запрос взрослому, токен школьника
  GET  /api/contacts/{token}                            → статус и карточка пробы
  POST /api/contacts/{token}/result                     → «получилось?» + следующая рекомендация
Взрослый:  GET/POST /a/{adult_token}                    → подтвердить / отказать / отметить итог
Взрослый-партнёр: /partner                              → анкета, проба уходит на проверку
Команда:   /admin (вход по ADMIN_TOKEN), /api/admin/*   → пробы, взрослые, журнал, метрика
Telegram:  POST /api/telegram/webhook/{secret}          → привязка взрослого к боту
"""
import csv
import io
import secrets
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qs

from fastapi import Depends, FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import admin, adult_page, bot, partner, public_pages
from .config import Settings, client_ip
from .contacts import ContactError, ContactService, contains_personal_data
from .db import Database
from .i18n import t
from .matching import MatchQuery, match, next_query
from .notify import Notifier, send_telegram
from .probes import FORMATS, INTERESTS, Catalog, CityInfo, localize

Lang = Literal["ru", "kk"]
Interest = Literal["hands", "tech", "people"]
Format = Literal["task", "talk", "visit"]


class ContactIn(BaseModel):
    probe_id: str = Field(max_length=64)
    revision: str | None = Field(default=None, max_length=64)
    nickname: str = Field(min_length=2, max_length=30)
    grade: int = Field(ge=7, le=12)
    lang: Lang = "ru"
    demo: bool = False  # заявки команды во время тестов: не идут в реальную метрику
    source: Literal["app", "qr"] = "app"  # qr — пришёл по QR-плакату организации


class ResultIn(BaseModel):
    done: bool
    liked: bool | None = None
    feedback: str | None = Field(default=None, max_length=300)
    lang: Lang = "ru"
    exclude: list[str] = Field(default_factory=list, max_length=50)


class AdminStatusIn(BaseModel):
    status: str
    note: str = Field(min_length=3, max_length=300)  # доказательство: «скрин переписки 13.12»


class RateLimiter:
    """Не больше N заявок с одного IP за окно — защита от спама взрослым."""

    def __init__(self, limit: int, window_s: int):
        self.limit, self.window = limit, window_s
        self.hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


IP_REQUESTS_PER_WINDOW = 30  # заявок с одного IP за 10 минут


def create_app(settings: Settings | None = None, sender=send_telegram) -> FastAPI:
    settings = settings or Settings.from_env()
    db = Database(settings.db_path, settings.db_schema)
    catalog = Catalog(db)
    if settings.seed_test_data:
        catalog.seed_from_json(settings.seed_file)  # только если база пустая
    city = CityInfo(settings.seed_file)
    notifier = Notifier(settings.telegram_bot_token, settings.telegram_team_chat_id, sender=sender)
    service = ContactService(db, catalog, notifier, settings.public_base_url)
    service.purge_old(settings.retention_days)
    # Целый класс в школьном Wi-Fi выходит в интернет с одного IP — лимит должен его пропускать.
    # От спама взрослому защищает отдельный лимит на пробу (contacts.PROBE_REQUESTS_PER_HOUR).
    limiter = RateLimiter(limit=IP_REQUESTS_PER_WINDOW, window_s=600)
    form_limiter = RateLimiter(limit=10, window_s=3600)

    app = FastAPI(title="Сынама API", version="0.2.0")
    app.state.catalog = catalog
    app.state.service = service
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        h = response.headers
        # Личные ссылки не должны передаваться сайтам, на которые уходит пользователь.
        h["Referrer-Policy"] = "no-referrer"
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        path = request.url.path
        if path.startswith(("/a/", "/admin", "/api/admin", "/api/contacts", "/v/", "/partner")):
            h["Cache-Control"] = "private, no-store"
            h["X-Robots-Tag"] = "noindex, nofollow"
        elif path in ("/", "/index.html", "/sw.js", "/app.js", "/styles.css", "/tokens.css"):
            h["Cache-Control"] = "no-cache"
        if "text/html" in h.get("content-type", "") and path not in ("/docs", "/redoc"):
            h["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                             "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; "
                                             "object-src 'none'; form-action 'self'")
        return response

    @app.exception_handler(ContactError)
    async def _contact_error(_: Request, exc: ContactError):
        return JSONResponse({"error": exc.code}, status_code=exc.status)

    def require_admin(request: Request):
        if not admin.is_admin(request, settings.admin_token):
            raise ContactError("forbidden", 403)

    def localize_results(results: list[dict], lang: str) -> list[dict]:
        cards = []
        for r in results:
            reasons = [t(lang, f"reason.{code}") for code in r["reasons"][:3]]
            # Даже у альтернативы без совпадения интереса проверены класс и наличие мест.
            if len(reasons) < 2:
                reasons.append("Сыныбыңа сай" if lang == "kk" else "Подходит твоему классу")
            if len(reasons) < 2:
                reasons.append("Бос орын бар" if lang == "kk" else "Есть свободные места")
            cards.append({**localize(r["probe"], lang, include_where=False),
                          "score": r["score"], "match": r["match"], "reasons": reasons})
        return cards

    # ---------- общее ----------
    @app.get("/api/health")
    def health():
        return {"ok": True, "probes": len(catalog.all())}

    @app.get("/api/meta")
    def meta(lang: Lang = "ru"):
        probes = catalog.all()
        return {
            "preview": settings.preview,
            "has_real": any(not p["is_test"] for p in probes),
            "city": city.city.get(lang) or city.city.get("ru"),
            "data_note": (city.data_note.get(lang) or city.data_note.get("ru")) if any(p["is_test"] for p in probes) else None,
            "interests": [{"id": i, "label": t(lang, f"interest.{i}")} for i in INTERESTS],
            "formats": [{"id": f, "label": t(lang, f"format.{f}")} for f in FORMATS],
            "safety": t(lang, "safety"),
        }

    # ---------- школьник ----------
    @app.get("/api/probes")
    def list_probes(grade: int = Query(ge=7, le=12), interest: Interest | None = None, lang: Lang = "ru",
                    max_hours: float | None = Query(default=None, gt=0, le=40), format: Format | None = None,
                    exclude: str = Query(default="", max_length=1000), limit: int = Query(default=3, ge=1, le=10)):
        q = MatchQuery(interest=interest, grade=grade, lang=lang, max_hours=max_hours, format=format,
                       exclude={x for x in exclude.split(",") if x})
        probes = catalog.all()
        ranked = match(probes, q, service.active_load(), len(probes))
        # Пример не должен скрывать единственную доступную настоящую пробу.
        items = ranked[:limit]
        elsewhere = []
        if interest and items and all(r["probe"]["is_test"] for r in items):
            elsewhere = [r for r in ranked[limit:] if not r["probe"]["is_test"]][:1]
        return {"items": localize_results(items, lang), "real_elsewhere": localize_results(elsewhere, lang)}

    @app.get("/api/probes/{probe_id}")
    def get_probe(probe_id: str, lang: Lang = "ru"):
        p = catalog.get(probe_id)
        if not p or not p["adult_confirmed"]:
            raise ContactError("probe_not_found", 404)
        return localize(p, lang, include_where=False)

    @app.post("/api/contacts", status_code=201)
    def create_contact(body: ContactIn, request: Request):
        if not limiter.allow(client_ip(request, settings)):
            raise ContactError("too_many_requests", 429)
        nickname = " ".join(body.nickname.split())
        if len(nickname) < 2 or not any(c.isalnum() for c in nickname):
            raise ContactError("validation")
        created = service.create(body.probe_id, nickname, body.grade, body.lang, is_demo=body.demo,
                                 source=body.source, expected_revision=body.revision)
        row = service.by_student_token(created["student_token"])
        return {"student_token": created["student_token"], "notify_channel": created["notify_channel"],
                **service.student_view(row, body.lang)}

    @app.get("/api/contacts/{token}")
    def get_contact(token: str, lang: Lang = "ru"):
        return service.student_view(service.by_student_token(token), lang)

    @app.post("/api/contacts/{token}/cancel")
    def cancel_contact(token: str, lang: Lang = "ru"):
        row = service.by_student_token(token)
        service.transition(row, "cancelled", "student")
        service.notify_cancel(row)
        return service.student_view(service.by_student_token(token), lang)

    @app.post("/api/contacts/{token}/result")
    def contact_result(token: str, body: ResultIn):
        row = service.by_student_token(token)
        service.student_result(row, body.done, body.liked, body.feedback)
        row = service.by_student_token(token)
        tried = catalog.get(row["probe_id"])
        liked = body.liked if body.liked is not None else body.done
        q = next_query(tried, liked, row["grade"], body.lang, set(body.exclude))
        nxt = match(catalog.all(), q, service.active_load(), limit=2)
        return {**service.student_view(row, body.lang), "next": localize_results(nxt, body.lang)}

    @app.delete("/api/contacts/{token}")
    def erase_contact(token: str):
        service.erase(service.by_student_token(token))
        return {"erased": True}

    # ---------- взрослый ----------
    @app.get("/a/{adult_token}", response_class=HTMLResponse)
    def adult_get(adult_token: str, lang: str | None = None, ok: int = 0):
        row = service.by_adult_token(adult_token)
        probe = catalog.get(row["probe_id"])
        lang = lang or probe["adult_lang"]
        adult = catalog.get_adult(row["adult_id"])
        links = {
            "relay": f"{settings.public_base_url}/partner?ref={adult['ref_code']}" if adult and adult["ref_code"] else None,
            "poster": f"{settings.public_base_url}/poster/{probe['id']}" if probe["status"] == "active" else None,
            "passport": service.passport_url(row["passport_code"]) if row["passport_code"] else None,
        }
        return adult_page.render(row, probe, lang, message=adult_page.done_message(lang) if ok else None, links=links)

    @app.post("/a/{adult_token}")
    async def adult_post(adult_token: str, request: Request, lang: str | None = None):
        form = parse_qs((await request.body()).decode("utf-8", "replace"))
        action = (form.get("action") or [""])[0]
        reply = (form.get("reply") or [""])[0].strip()[:300] or None
        feedback = (form.get("adult_feedback") or [""])[0].strip()[:200] or None
        row = service.by_adult_token(adult_token)
        probe = catalog.get(row["probe_id"])
        lang = lang or probe["adult_lang"]
        mapping = {"confirm": "confirmed", "decline": "declined", "completed": "completed",
                   "not_completed": "not_completed", "repeat": "repeat_invited"}
        if action not in mapping:
            raise ContactError("unknown_action")
        lang = lang if lang in ("ru", "kk") else "ru"
        error = None
        if action == "confirm" and len(reply or "") < 5:
            error = adult_page.need_reply_message(lang)
        if (action == "confirm" and contains_personal_data(reply or "")) or (
                action == "completed" and contains_personal_data(feedback or "")):
            error = adult_page.privacy_message(lang)
        if error:
            return HTMLResponse(adult_page.render(row, probe, lang, error=error, reply=reply, feedback=feedback),
                                status_code=400)
        reasons = {"busy": "Нет времени на этой неделе", "closed": "Проба больше не проводится"}
        reason = reasons.get((form.get("decline_reason") or [""])[0]) if action == "decline" else None
        try:
            service.transition(row, mapping[action], "adult", note=reason,
                               adult_reply=reply if action == "confirm" else None,
                               adult_feedback=feedback if action == "completed" else None)
        except ContactError as exc:
            if exc.code not in ("probe_full", "transition_not_allowed"):
                raise
            if exc.code == "probe_full":
                error = ("Орын бос емес. Сұраныстан бас тартыңыз." if lang == "kk" else
                         "Свободных мест уже нет. Отклоните запрос.")
            else:
                error = ("Сұраныстың күйі өзгерді. Бетті жаңартыңыз." if lang == "kk" else
                         "Статус запроса изменился. Обновите страницу.")
            current = service.by_adult_token(adult_token)
            return HTMLResponse(adult_page.render(current, probe, lang, error=error, reply=reply, feedback=feedback),
                                status_code=409)
        # Post/Redirect/Get: обновление страницы не отправит форму повторно.
        return RedirectResponse(f"/a/{adult_token}?lang={lang}&ok=1", status_code=303)

    # ---------- команда ----------
    @app.get("/api/admin/metrics", dependencies=[Depends(require_admin)])
    def admin_metrics():
        return service.metrics()

    @app.get("/api/admin/contacts", dependencies=[Depends(require_admin)])
    def admin_contacts():
        return {"items": service.admin_list()}

    @app.get("/api/admin/contacts.csv", dependencies=[Depends(require_admin)])
    def admin_contacts_csv():
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["id", "date", "student", "grade", "probe", "adult", "status", "channel",
                    "test_probe", "demo", "evidence", "confirmed_at", "confirmed_by", "forwarded_at"])

        def cell(value):
            # Excel не должен исполнять текст анкеты или заметки как формулу.
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                return "'" + value
            return value
        for c in service.admin_list():
            notes = "; ".join(e["note"] for e in c["events"] if e["note"])
            dates = {event["status"]: event["at"] for event in c["events"]}
            values = [c["id"], c["created_at"], c["nickname"], c["grade"], c["probe_id"], c["adult_id"],
                      c["status"], c["notify_channel"], c["is_test_probe"], c["is_demo"], notes,
                      dates.get("confirmed"), admin.confirmation_source(c), dates.get("forwarded")]
            w.writerow(map(cell, values))
        return PlainTextResponse("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8")

    @app.post("/api/admin/contacts/{contact_id}/status", dependencies=[Depends(require_admin)])
    def admin_set_status(contact_id: int, body: AdminStatusIn):
        if not admin.valid_note(body.note):
            raise ContactError("invalid_evidence")
        service.transition(service.by_id(contact_id), body.status, "admin", note=body.note.strip())
        return {"ok": True}

    # ---------- Telegram-бот ----------
    @app.post("/api/telegram/webhook/{secret}")
    async def telegram_webhook(secret: str, request: Request):
        expected = settings.telegram_webhook_secret
        header = request.headers.get("x-telegram-bot-api-secret-token", "")
        if not settings.telegram_bot_token or not expected or not secrets.compare_digest(secret.encode(), expected.encode()) \
                or not secrets.compare_digest(header.encode(), expected.encode()):
            raise ContactError("forbidden", 403)
        bot.handle_update(await request.json(), catalog, notifier)
        return {"ok": True}

    # ---------- HTML: анкета партнёра и админка ----------
    partner.register(app, catalog, notifier, settings, form_limiter)
    public_pages.register(app, catalog, service, settings)
    admin.register(app, catalog, service, notifier, settings, form_limiter)

    # Фронтенд (PWA) раздаём с того же сервера, если папка есть.
    if Path(settings.frontend_dir).is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")

    return app
# Запуск: uvicorn app.main:create_app --factory
