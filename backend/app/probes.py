"""Пробы и взрослые: хранение в SQLite, проверка данных, публичная карточка на нужном языке.

Проба в виде словаря (так её видит алгоритм подбора):
  id, adult_id, adult_lang, status, is_test, adult_confirmed (= status == 'active'),
  interests, format, duration_hours, min_grade, max_grade, capacity, district, skills,
  ru {title, what_to_do, success, question, adult_role, org, where}, kk {...}
"""
import hashlib
import json
import secrets
from pathlib import Path

from .db import Database, now_iso
from .i18n import duration_label, norm_lang, t

INTERESTS = ("hands", "tech", "people")
FORMATS = ("task", "talk", "visit")
DISTRICTS = ("center", "north_east", "depot", "zachagansk", "online")
STATUSES = ("pending", "active", "hidden")
TEXT_FIELDS = ("title", "what_to_do", "success", "question", "adult_role", "org", "where")
REQUIRED_TEXT = ("title", "what_to_do", "success", "adult_role", "org")
DATA_FIELDS = ("interests", "format", "duration_hours", "min_grade", "max_grade", "capacity",
               "district", "skills", "ru", "kk")


class ProbeDataError(ValueError):
    pass


def validate_probe(p: dict) -> None:
    pid = p.get("id", "?")
    for k in ("interests", "format", "duration_hours", "min_grade", "max_grade", "capacity", "district"):
        if k not in p:
            raise ProbeDataError(f"probe {pid}: нет поля {k}")
    if not p["interests"] or any(i not in INTERESTS for i in p["interests"]):
        raise ProbeDataError(f"probe {pid}: неверные interests")
    if p["format"] not in FORMATS:
        raise ProbeDataError(f"probe {pid}: неверный format")
    if p["district"] not in DISTRICTS:
        raise ProbeDataError(f"probe {pid}: неверный district")
    if not (7 <= int(p["min_grade"]) <= int(p["max_grade"]) <= 12):
        raise ProbeDataError(f"probe {pid}: неверный диапазон классов")
    if not (0 < float(p["duration_hours"]) <= 40) or not (1 <= int(p["capacity"]) <= 50):
        raise ProbeDataError(f"probe {pid}: неверная длительность или число мест")
    # Достаточно одного языка целиком: второй подставится из него, пока команда не переведёт.
    if not any(all((p.get(lang) or {}).get(f) for f in REQUIRED_TEXT) for lang in ("ru", "kk")):
        raise ProbeDataError(f"probe {pid}: нужны тексты {REQUIRED_TEXT} хотя бы на одном языке")


def revision(p: dict) -> str:
    """Версия предложения для проверки перед записью. Адрес и контакты в хеш не входят."""
    data = {k: p.get(k) for k in ("id", "adult_id", "is_test", "format", "duration_hours", "district",
                                  "min_grade", "max_grade")}
    for lang in ("ru", "kk"):
        data[lang] = {k: v for k, v in (p.get(lang) or {}).items() if k in TEXT_FIELDS and k != "where"}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:20]


def localize(p: dict, lang: str, include_where: bool = True) -> dict:
    """Публичная карточка пробы. Приватное (контакты взрослого) сюда не попадает."""
    lang = norm_lang(lang)
    other = "kk" if lang == "ru" else "ru"

    # Метка нужна и для неполного перевода. Приватное место не учитываем, пока оно скрыто.
    current, fallback = p.get(lang) or {}, p.get(other) or {}
    fields = [f for f in TEXT_FIELDS if include_where or f != "where"]
    needs_fallback = any(not current.get(f) and fallback.get(f) for f in fields)

    card = {
        "id": p["id"],
        "revision": revision(p),
        "interests": p["interests"],
        "format": p["format"],
        "format_label": t(lang, f"format.{p['format']}"),
        "duration_hours": p["duration_hours"],
        "duration_label": duration_label(p["duration_hours"], lang),
        "min_grade": p["min_grade"],
        "max_grade": p["max_grade"],
        "district": p["district"],
        "district_label": t(lang, f"district.{p['district']}"),
        "adult_lang": p["adult_lang"],
        "is_test": p["is_test"],
        "fallback_lang": other if needs_fallback else None,
        **{f: current.get(f) or fallback.get(f) or "" for f in fields},
    }
    return card


def new_id(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(4)}"


class Catalog:
    """Доступ к пробам и взрослым в БД."""

    def __init__(self, db: Database):
        self.db = db

    # ---------- взрослые ----------
    def create_adult(self, name: str, lang: str = "ru", contact_note: str | None = None,
                     is_test: bool = False, consent: bool = False, adult_id: str | None = None,
                     chat_id: str | None = None, referred_by: str | None = None) -> str:
        adult_id = adult_id or new_id("adult")
        with self.db.connect() as c:
            c.execute("INSERT INTO adults(id, name, lang, contact_note, telegram_chat_id, link_code, consent_at, "
                      "is_test, ref_code, referred_by, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                      (adult_id, name.strip(), norm_lang(lang), contact_note, chat_id, secrets.token_urlsafe(9),
                       now_iso() if consent else None, int(is_test), secrets.token_urlsafe(6), referred_by, now_iso()))
        return adult_id

    def adult_by_ref(self, ref_code: str):
        """Эстафета: взрослый, который пригласил коллегу своей ссылкой /partner?ref=..."""
        if not ref_code:
            return None
        with self.db.connect() as c:
            return c.execute("SELECT * FROM adults WHERE ref_code = ?", (ref_code,)).fetchone()

    def get_adult(self, adult_id: str):
        with self.db.connect() as c:
            return c.execute("SELECT * FROM adults WHERE id = ?", (adult_id,)).fetchone()

    def adult_by_link_code(self, code: str):
        with self.db.connect() as c:
            return c.execute("SELECT * FROM adults WHERE link_code = ?", (code,)).fetchone()

    def list_adults(self):
        with self.db.connect() as c:
            return c.execute(
                "SELECT a.*, (SELECT COUNT(*) FROM probes p WHERE p.adult_id = a.id) AS probes, "
                "(SELECT name FROM adults r WHERE r.id = a.referred_by) AS referred_by_name, "
                "(SELECT COUNT(*) FROM adults i WHERE i.referred_by = a.id) AS invited "
                "FROM adults a ORDER BY a.is_test, a.created_at DESC").fetchall()

    def update_adult(self, adult_id: str, name: str, lang: str, contact_note: str | None,
                     chat_id: str | None, consent: bool) -> None:
        with self.db.connect() as c:
            # После отключения или отзыва согласия прежняя ссылка не должна привязать чужой чат.
            c.execute("UPDATE adults SET name = ?, lang = ?, contact_note = ?, "
                      "link_code = CASE WHEN COALESCE(telegram_chat_id, '') <> ? OR ? = 0 "
                      "THEN ? ELSE link_code END, "
                      "telegram_chat_id = ?, "
                      "consent_at = CASE WHEN ? = 1 THEN COALESCE(consent_at, ?) ELSE NULL END WHERE id = ?",
                      (name.strip(), norm_lang(lang), contact_note or None, chat_id or "", int(consent),
                       secrets.token_urlsafe(12), chat_id or None, int(consent), now_iso(), adult_id))
            if not consent:  # согласие отозвано — его пробы больше не принимают заявки
                c.execute("UPDATE probes SET status = 'hidden', updated_at = ? "
                          "WHERE adult_id = ? AND status = 'active'", (now_iso(), adult_id))
                # Не оставляем в карточках приглашения на встречи, которые больше не подтверждены.
                ts = now_iso()
                closed = c.execute("UPDATE contacts SET status = 'cancelled', adult_reply = NULL, updated_at = ? "
                                   "WHERE adult_id = ? AND status IN ('requested','confirmed') RETURNING id",
                                   (ts, adult_id)).fetchall()
                for row in closed:
                    c.execute("INSERT INTO contact_events(contact_id, status, actor, note, at) "
                              "VALUES (?, 'cancelled', 'system', 'consent_revoked', ?)", (row["id"], ts))

    def link_telegram(self, code: str, chat_id: str):
        """Принимаем код ровно один раз, даже при одновременных нажатиях Start."""
        with self.db.connect() as c:
            linked = c.execute(
                "UPDATE adults SET telegram_chat_id = ?, link_code = ? "
                "WHERE link_code = ? AND telegram_chat_id IS NULL AND consent_at IS NOT NULL RETURNING *",
                (str(chat_id), secrets.token_urlsafe(12), code)).fetchone()
            if linked:
                return linked, "linked"
            adult = c.execute("SELECT * FROM adults WHERE link_code = ? AND consent_at IS NOT NULL",
                              (code,)).fetchone()
            if not adult:
                return None, "unknown"
            return adult, "already" if adult["telegram_chat_id"] == str(chat_id) else "conflict"

    # ---------- пробы ----------
    def _row_to_probe(self, row) -> dict:
        p = json.loads(row["data"])
        p.update({
            "id": row["id"], "adult_id": row["adult_id"], "adult_lang": row["adult_lang"],
            "status": row["status"], "is_test": bool(row["is_test"]), "source": row["source"],
            # Взрослый подтвердил участие: проба включена и (для реальной) согласие не отозвано.
            "adult_confirmed": row["status"] == "active" and (
                bool(row["is_test"]) or (not row["adult_is_test"] and bool(row["adult_consent_at"]))),
        })
        p.setdefault("skills", [])
        return p

    _SELECT = ("SELECT p.*, a.lang AS adult_lang, a.is_test AS adult_is_test, a.consent_at AS adult_consent_at "
               "FROM probes p JOIN adults a ON a.id = p.adult_id")

    def _check_real(self, adult_id: str) -> None:
        """Реальной (идёт в метрику) может быть только проба реального взрослого, давшего согласие."""
        adult = self.get_adult(adult_id)
        if not adult or adult["is_test"] or not adult["consent_at"]:
            raise ProbeDataError("реальной может быть только проба реального взрослого с согласием")

    def get(self, probe_id: str) -> dict | None:
        with self.db.connect() as c:
            row = c.execute(self._SELECT + " WHERE p.id = ?", (probe_id,)).fetchone()
        return self._row_to_probe(row) if row else None

    def for_booking(self, c, probe_id: str) -> dict | None:
        """Проверка места и создание заявки должны идти в одной транзакции."""
        if c.kind == "sqlite":
            c.execute("BEGIN IMMEDIATE")
        lock = " FOR UPDATE" if c.kind == "postgres" else ""
        row = c.execute(self._SELECT + " WHERE p.id = ?" + lock, (probe_id,)).fetchone()
        return self._row_to_probe(row) if row else None

    def all(self) -> list[dict]:
        """Только активные пробы — их видят школьники."""
        with self.db.connect() as c:
            rows = c.execute(self._SELECT + " WHERE p.status = 'active' "
                             "AND (p.is_test = 1 OR (a.is_test = 0 AND a.consent_at IS NOT NULL)) "
                             "ORDER BY p.id").fetchall()
        return [self._row_to_probe(r) for r in rows]

    def list_all(self) -> list[dict]:
        with self.db.connect() as c:
            rows = c.execute(self._SELECT + " ORDER BY CASE p.status WHEN 'pending' THEN 0 WHEN 'active' THEN 1 "
                             "ELSE 2 END, p.is_test, p.updated_at DESC").fetchall()
        return [self._row_to_probe(r) for r in rows]

    def save_probe(self, p: dict, adult_id: str, status: str, is_test: bool,
                   source: str = "team", probe_id: str | None = None) -> str:
        if status not in STATUSES:
            raise ProbeDataError("неверный статус")
        if not self.get_adult(adult_id):
            raise ProbeDataError("взрослый не найден")
        if not is_test:
            self._check_real(adult_id)
        probe_id = probe_id or p.get("id") or new_id("probe")
        p = {**p, "id": probe_id}
        validate_probe(p)
        data = json.dumps({k: p[k] for k in DATA_FIELDS if k in p}, ensure_ascii=False)
        ts = now_iso()
        with self.db.connect() as c:
            c.execute(
                "INSERT INTO probes(id, adult_id, data, status, is_test, source, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET adult_id = excluded.adult_id, "
                "data = excluded.data, status = excluded.status, is_test = excluded.is_test, "
                "updated_at = excluded.updated_at",
                (probe_id, adult_id, data, status, int(is_test), source, ts, ts))
        return probe_id

    def set_status(self, probe_id: str, status: str) -> None:
        if status not in STATUSES:
            raise ProbeDataError("неверный статус")
        if status == "active":
            probe = self.get(probe_id)
            if not probe:
                raise ProbeDataError("проба не найдена")
            if not probe["is_test"]:
                self._check_real(probe["adult_id"])
        with self.db.connect() as c:
            c.execute("UPDATE probes SET status = ?, updated_at = ? WHERE id = ?", (status, now_iso(), probe_id))

    def set_test(self, probe_id: str, is_test: bool) -> None:
        if not is_test:
            probe = self.get(probe_id)
            if not probe:
                raise ProbeDataError("проба не найдена")
            self._check_real(probe["adult_id"])
        with self.db.connect() as c:
            c.execute("UPDATE probes SET is_test = ?, updated_at = ? WHERE id = ?", (int(is_test), now_iso(), probe_id))

    def count(self) -> int:
        with self.db.connect() as c:
            return c.execute("SELECT COUNT(*) AS n FROM probes").fetchone()["n"]

    # ---------- начальные данные ----------
    def seed_from_json(self, path: str) -> int:
        """Если база пустая — загрузить тестовые пробы из JSON (все помечены is_test)."""
        if self.count() > 0 or not Path(path).exists():
            return 0
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        n = 0
        for i, p in enumerate(raw["probes"], 1):
            adult_id = p["adult_id"]
            if not self.get_adult(adult_id):
                self.create_adult(f"Тестовый взрослый {i}", p.get("adult_lang", "ru"),
                                  is_test=True, consent=True, adult_id=adult_id)
            self.save_probe(p, adult_id, "active" if p.get("adult_confirmed", True) else "pending",
                            is_test=p.get("is_test", True), source="seed", probe_id=p["id"])
            n += 1
        return n


class CityInfo:
    """Город и пометка о данных — из JSON (меняются редко)."""

    def __init__(self, path: str):
        raw = json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else {}
        self.city = raw.get("city", {"ru": "Уральск", "kk": "Орал"})
        self.data_note = raw.get("data_note", {})
