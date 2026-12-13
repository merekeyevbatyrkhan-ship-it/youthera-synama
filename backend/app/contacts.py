"""Заявки школьника к взрослому: создание, машина статусов, метрика.

Машина статусов (кто какой переход может сделать):

    requested ──adult──▶ confirmed ──student/adult──▶ completed ──adult──▶ repeat_invited
        │                    │
        ├─adult──▶ declined  ├─student/adult──▶ not_completed
        └─student─▶ cancelled└─student──▶ cancelled

Каждый переход пишется в contact_events — это и есть журнал контактов для метрики.
"""
import re
import secrets
from datetime import datetime, timedelta, timezone

from .db import Database, now_iso
from .i18n import duration_label, t
from .probes import localize

TRANSITIONS: dict[str, dict[str, set[str]]] = {
    "requested": {"confirmed": {"adult"}, "declined": {"adult"}, "cancelled": {"student"}},
    "confirmed": {"completed": {"student", "adult"}, "not_completed": {"student", "adult"},
                  "cancelled": {"student"}},
    "completed": {"repeat_invited": {"adult"}},
}
ACTIVE = ("requested", "confirmed")  # занимают место у взрослого
CONFIRMED_OR_LATER = ("confirmed", "completed", "not_completed", "repeat_invited")
PASSPORT_STATUSES = ("completed", "repeat_invited")  # запись в паспорте проб
REQUEST_HOLD_HOURS = 72  # сколько запрос без ответа держит место
# Защита взрослого от спама: не больше N новых заявок на одну пробу за час. Считаем по базе,
# а не в памяти, поэтому лимит общий для всех экземпляров функции на Vercel. Отменённые заявки
# тоже считаются: место они освобождают, а сообщение взрослому уже ушло.
PROBE_REQUESTS_PER_HOUR = 6

# Защита персональных данных несовершеннолетних: не принимаем телефоны, почту, ссылки.
_PHONE = re.compile(r"(\d[\s\-()]*){7,}")
_EMAIL_OR_LINK = re.compile(r"@|https?://|www\.|t\.me/", re.IGNORECASE)


class ContactError(Exception):
    def __init__(self, code: str, status: int = 400):
        super().__init__(code)
        self.code = code
        self.status = status


def contains_personal_data(text: str) -> bool:
    return bool(_PHONE.search(text) or _EMAIL_OR_LINK.search(text))


def can_transition(current: str, new: str, actor: str) -> bool:
    if actor == "admin":  # команда фиксирует подтверждение, полученное вне продукта
        return new in TRANSITIONS.get(current, {})
    return actor in TRANSITIONS.get(current, {}).get(new, set())


class ContactService:
    def __init__(self, db: Database, catalog, notifier, public_base_url: str):
        self.db = db
        self.catalog = catalog
        self.notifier = notifier
        self.base_url = public_base_url

    # ---------- чтение ----------
    def active_load(self) -> dict[str, int]:
        """Сколько активных заявок у каждой пробы (для учёта мест).

        Запрос без ответа дольше REQUEST_HOLD_HOURS место больше не держит: взрослый молчит,
        а другие школьники не должны упираться в «мест нет».
        """
        stale = (datetime.now(timezone.utc) - timedelta(hours=REQUEST_HOLD_HOURS)).replace(microsecond=0).isoformat()
        with self.db.connect() as c:
            rows = c.execute(
                f"SELECT probe_id, COUNT(*) n FROM contacts WHERE status IN ({','.join('?' * len(ACTIVE))}) "
                "AND NOT (status = 'requested' AND created_at < ?) GROUP BY probe_id", (*ACTIVE, stale)).fetchall()
        return {r["probe_id"]: r["n"] for r in rows}

    def recent_requests(self, probe_id: str) -> int:
        """Сколько заявок на пробу создано за последний час (в любом статусе)."""
        since = (datetime.now(timezone.utc) - timedelta(hours=1)).replace(microsecond=0).isoformat()
        with self.db.connect() as c:
            return c.execute("SELECT COUNT(*) AS n FROM contacts WHERE probe_id = ? AND created_at >= ?",
                             (probe_id, since)).fetchone()["n"]

    def by_student_token(self, token: str):
        with self.db.connect() as c:
            row = c.execute("SELECT * FROM contacts WHERE student_token = ?", (token,)).fetchone()
        if not row:
            raise ContactError("contact_not_found", 404)
        return row

    def by_adult_token(self, token: str):
        with self.db.connect() as c:
            row = c.execute("SELECT * FROM contacts WHERE adult_token = ?", (token,)).fetchone()
        if not row:
            raise ContactError("contact_not_found", 404)
        return row

    def by_id(self, contact_id: int):
        with self.db.connect() as c:
            row = c.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,)).fetchone()
        if not row:
            raise ContactError("contact_not_found", 404)
        return row

    def by_passport(self, code: str):
        with self.db.connect() as c:
            row = c.execute("SELECT * FROM contacts WHERE passport_code = ?", (code,)).fetchone()
        if not row or row["status"] not in PASSPORT_STATUSES:
            raise ContactError("passport_not_found", 404)
        return row

    def passport_url(self, code: str) -> str:
        return f"{self.base_url}/v/{code}"

    def adult_link(self, adult_token: str) -> str:
        return f"{self.base_url}/a/{adult_token}"

    def adult_message(self, row) -> str:
        probe = self.catalog.get(row["probe_id"])
        lang = probe["adult_lang"]
        card = localize(probe, lang)
        return t(lang, "adult_msg", nickname=row["nickname"], grade=row["grade"], title=card["title"],
                 duration=duration_label(probe["duration_hours"], lang),
                 link=self.adult_link(row["adult_token"]))

    def student_view(self, row, lang: str) -> dict:
        """Карточка для школьника. Место пробы показываем только после подтверждения."""
        probe = self.catalog.get(row["probe_id"])
        confirmed = row["status"] in CONFIRMED_OR_LATER
        return {
            "status": row["status"],
            "status_label": t(lang, f"status.{row['status']}"),
            # telegram — запрос ушёл взрослому; manual — его передаст команда; pending — ещё отправляется.
            "delivery": row["notify_channel"],
            "nickname": row["nickname"],
            "grade": row["grade"],
            "probe": localize(probe, lang, include_where=confirmed) if probe else None,
            "adult_reply": row["adult_reply"] if confirmed else None,
            "student_feedback": row["student_feedback"],
            "adult_feedback": row["adult_feedback"] if confirmed else None,
            "passport": ({"code": row["passport_code"], "url": self.passport_url(row["passport_code"]),
                          "verified_by_adult": row["completed_by"] in ("adult", "admin")}
                         if row["passport_code"] and row["status"] in PASSPORT_STATUSES else None),
            "safety": t(lang, "safety"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # ---------- запись ----------
    def _log(self, c, contact_id: int, status: str, actor: str, note: str | None = None):
        c.execute("INSERT INTO contact_events(contact_id, status, actor, note, at) VALUES (?,?,?,?,?)",
                  (contact_id, status, actor, note, now_iso()))

    def create(self, probe_id: str, nickname: str, grade: int, lang: str, is_demo: bool = False,
               source: str = "app") -> dict:
        probe = self.catalog.get(probe_id)
        if not probe or not probe.get("adult_confirmed"):
            raise ContactError("probe_not_found", 404)
        if not (probe["min_grade"] <= grade <= probe["max_grade"]):
            raise ContactError("grade_not_allowed")
        nickname = " ".join(nickname.split())
        if contains_personal_data(nickname):
            raise ContactError("no_personal_data")
        if self.active_load().get(probe_id, 0) >= probe["capacity"]:
            raise ContactError("probe_full", 409)
        if self.recent_requests(probe_id) >= PROBE_REQUESTS_PER_HOUR:
            raise ContactError("probe_busy", 429)

        student_token = secrets.token_urlsafe(16)
        adult_token = secrets.token_urlsafe(16)
        ts = now_iso()
        with self.db.connect() as c:
            cur = c.execute(
                "INSERT INTO contacts(probe_id, adult_id, nickname, grade, lang, status, student_token, "
                "adult_token, notify_channel, is_test_probe, is_demo, source, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING id",
                (probe_id, probe["adult_id"], nickname, grade, lang, "requested", student_token,
                 adult_token, "pending", int(probe["is_test"]), int(is_demo), source if source in ("app", "qr") else "app",
                 ts, ts))
            contact_id = cur.fetchone()["id"]
            self._log(c, contact_id, "requested", "student")
        row = self.by_student_token(student_token)

        message = self.adult_message(row)
        adult = self.catalog.get_adult(probe["adult_id"])
        team_message = t("ru", "team_msg", adult_id=f"{adult['name']} / {adult['id']}" if adult else probe["adult_id"],
                         message=message)
        button = (t(probe["adult_lang"], "open_request"), self.adult_link(adult_token))
        channel = self.notifier.notify_adult(adult, message, team_message, button)
        with self.db.connect() as c:
            c.execute("UPDATE contacts SET notify_channel = ? WHERE id = ?", (channel, contact_id))
        return {"contact_id": contact_id, "student_token": student_token, "notify_channel": channel}

    def transition(self, row, new_status: str, actor: str, note: str | None = None,
                   adult_reply: str | None = None, adult_feedback: str | None = None) -> None:
        if not can_transition(row["status"], new_status, actor):
            raise ContactError("transition_not_allowed", 409)
        if adult_feedback and contains_personal_data(adult_feedback):
            adult_feedback = None  # отзыв наставника виден в паспорте — без телефонов и ссылок
        # Паспорт проб: запись появляется, когда проба прошла после подтверждения взрослым.
        passport = secrets.token_urlsafe(8) if new_status == "completed" else None
        with self.db.connect() as c:
            # Условие status = ? защищает от двойного нажатия / гонки.
            cur = c.execute(
                "UPDATE contacts SET status = ?, adult_reply = COALESCE(?, adult_reply), "
                "adult_feedback = COALESCE(?, adult_feedback), passport_code = COALESCE(passport_code, ?), "
                "completed_by = CASE WHEN ? = 'completed' THEN ? ELSE completed_by END, updated_at = ? "
                "WHERE id = ? AND status = ?",
                (new_status, adult_reply, adult_feedback, passport, new_status, actor, now_iso(),
                 row["id"], row["status"]))
            if cur.rowcount == 0:
                raise ContactError("transition_not_allowed", 409)
            self._log(c, row["id"], new_status, actor, note)

    def student_result(self, row, done: bool, liked: bool | None, feedback: str | None) -> None:
        feedback = (feedback or "").strip() or None
        if feedback and contains_personal_data(feedback):
            raise ContactError("no_personal_data")
        if row["status"] == "confirmed":
            self.transition(row, "completed" if done else "not_completed", "student")
        elif row["status"] not in ("completed", "not_completed", "repeat_invited"):
            raise ContactError("transition_not_allowed", 409)
        with self.db.connect() as c:
            c.execute("UPDATE contacts SET student_feedback = COALESCE(?, student_feedback), "
                      "student_liked = COALESCE(?, student_liked), updated_at = ? WHERE id = ?",
                      (feedback, None if liked is None else int(liked), now_iso(), row["id"]))

    def erase(self, row) -> None:
        """Право школьника удалить свои данные. Статистика (статусы) остаётся обезличенной."""
        with self.db.connect() as c:
            c.execute("UPDATE contacts SET nickname = '—', student_feedback = NULL, adult_reply = NULL, "
                      "passport_code = NULL, adult_feedback = NULL, "
                      "status = CASE WHEN status IN ('requested','confirmed') THEN 'cancelled' ELSE status END, "
                      "updated_at = ? WHERE id = ?", (now_iso(), row["id"]))
            self._log(c, row["id"], "erased", "student")

    def purge_old(self, days: int) -> int:
        """Обезличить заявки старше N дней (минимизация хранения данных)."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=int(days))).replace(microsecond=0).isoformat()
        with self.db.connect() as c:
            cur = c.execute(
                "UPDATE contacts SET nickname = '—', student_feedback = NULL, adult_reply = NULL "
                "WHERE nickname != '—' AND created_at < ?", (cutoff,))
            return cur.rowcount

    # ---------- метрика ----------
    def metrics(self) -> dict:
        """Главная метрика: контакты, подтверждённые второй стороной (взрослым или командой по доказательству).

        real_* — только реальные пробы (is_test=false) и не демо-заявки команды.
        """
        with self.db.connect() as c:
            rows = c.execute(
                "SELECT c.*, EXISTS(SELECT 1 FROM contact_events e WHERE e.contact_id = c.id "
                "AND e.status = 'confirmed') AS was_confirmed, a.is_test AS adult_is_test, "
                "a.consent_at AS adult_consent_at FROM contacts c LEFT JOIN adults a ON a.id = c.adult_id").fetchall()

        def summarize(rs):
            confirmed = [r for r in rs if r["was_confirmed"]]
            return {
                "requests": len(rs),
                "confirmed": len(confirmed),
                "completed": sum(r["status"] in ("completed", "repeat_invited") for r in rs),
                "repeat_invited": sum(r["status"] == "repeat_invited" for r in rs),
                "declined": sum(r["status"] == "declined" for r in rs),
                "unique_adults_confirmed": len({r["adult_id"] for r in confirmed}),
                # Приблизительно: ник+класс. Аккаунтов нет намеренно.
                "unique_students_confirmed": len({(r["nickname"], r["grade"]) for r in confirmed}),
                "confirmation_rate": round(len(confirmed) / len(rs), 3) if rs else None,
            }

        # Реальный контакт: реальная проба, не демо команды, и взрослый реальный и с согласием.
        real = [r for r in rows if not r["is_test_probe"] and not r["is_demo"]
                and r["adult_is_test"] == 0 and r["adult_consent_at"]]
        return {
            "metric": "Подтверждённые второй стороной контакты школьника с местной возможностью",
            "baseline": 0,
            "target_72h": {"confirmed": 3, "unique_students_confirmed": 3, "unique_adults_confirmed": 2},
            "real": summarize(real),
            "all_including_test": summarize(rows),
            "by_channel": {ch: sum(r["notify_channel"] == ch for r in rows) for ch in ("telegram", "manual")},
            "by_source": {src: sum(r["source"] == src for r in rows) for src in ("app", "qr")},
            "passports": {"issued": sum(bool(r["passport_code"]) for r in rows),
                          "real": sum(bool(r["passport_code"]) for r in real)},
        }

    def admin_list(self) -> list[dict]:
        with self.db.connect() as c:
            rows = c.execute("SELECT * FROM contacts ORDER BY id DESC").fetchall()
            events = c.execute("SELECT * FROM contact_events ORDER BY id").fetchall()
        by_contact: dict[int, list] = {}
        for e in events:
            by_contact.setdefault(e["contact_id"], []).append(
                {"status": e["status"], "actor": e["actor"], "note": e["note"], "at": e["at"]})
        out = []
        for r in rows:
            out.append({
                "id": r["id"], "probe_id": r["probe_id"], "adult_id": r["adult_id"],
                "nickname": r["nickname"], "grade": r["grade"], "status": r["status"],
                "notify_channel": r["notify_channel"], "is_test_probe": bool(r["is_test_probe"]),
                "source": r["source"], "passport_url": self.passport_url(r["passport_code"]) if r["passport_code"] else None,
                "adult_feedback": r["adult_feedback"],
                "is_demo": bool(r["is_demo"]), "student_liked": r["student_liked"],
                "student_feedback": r["student_feedback"], "adult_reply": r["adult_reply"],
                "created_at": r["created_at"],
                # Для ручной пересылки взрослому, если Telegram не сработал:
                "adult_link": self.adult_link(r["adult_token"]),
                "adult_message": self.adult_message(r) if self.catalog.get(r["probe_id"]) else None,
                "events": by_contact.get(r["id"], []),
            })
        return out
