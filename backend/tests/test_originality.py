"""Паспорт проб, эстафета наставников, QR-плакат и миграция живой базы."""
import re
import sqlite3

from app.config import Settings
from app.db import Database
from test_api import ADMIN, adult_token, client, make_client, sent  # noqa: F401 — фикстуры
from test_partner_admin import PARTNER_FORM, login


def confirmed_contact(client, sent, probe_id="tech-site-bugs", source="app"):
    r = client.post("/api/contacts", json={"probe_id": probe_id, "nickname": "Aru", "grade": 9, "source": source})
    token = r.json()["student_token"]
    at = adult_token(sent[-1][1])
    client.post(f"/a/{at}", data={"action": "confirm", "reply": "Суббота 11:00"})
    return token, at


def test_passport_issued_when_adult_marks_completed(client, sent):
    token, at = confirmed_contact(client, sent)
    assert client.get(f"/api/contacts/{token}").json()["passport"] is None
    page = client.get(f"/a/{at}").text
    assert 'name="adult_feedback"' in page

    client.post(f"/a/{at}", data={"action": "completed", "adult_feedback": "Нашёл 5 ошибок сам"})
    v = client.get(f"/api/contacts/{token}").json()
    assert v["passport"]["verified_by_adult"] is True
    assert v["adult_feedback"] == "Нашёл 5 ошибок сам"
    url = v["passport"]["url"]
    assert url.startswith("https://synama.test/v/")

    entry = client.get(url.replace("https://synama.test", ""))
    assert entry.status_code == 200
    assert "Подлинная запись" in entry.text and "Aru" in entry.text and "<svg" in entry.text
    assert "ТЕСТОВАЯ ЗАПИСЬ" in entry.text  # тестовая проба честно помечена
    assert "Нашёл 5 ошибок сам" in entry.text
    assert "шынайы жазбасы" in client.get(url.replace("https://synama.test", "") + "?lang=kk").text

    # После «пригласить снова» запись остаётся, после удаления данных — исчезает.
    client.post(f"/a/{at}", data={"action": "repeat"})
    assert "пригласил снова" in client.get(url.replace("https://synama.test", "")).text
    client.delete(f"/api/contacts/{token}")
    assert client.get(url.replace("https://synama.test", "")).status_code == 404


def test_passport_when_student_marks_result_and_no_pd_in_feedback(client, sent):
    token, at = confirmed_contact(client, sent)
    r = client.post(f"/api/contacts/{token}/result", json={"done": True, "liked": True}).json()
    assert r["passport"]["verified_by_adult"] is False
    page = client.get(r["passport"]["url"].replace("https://synama.test", "")).text
    assert "итог отметил школьник" in page

    token2, at2 = confirmed_contact(client, sent, probe_id="tech-talk-developer")
    client.post(f"/a/{at2}", data={"action": "completed", "adult_feedback": "звоните 87011234567"})
    assert client.get(f"/api/contacts/{token2}").json()["adult_feedback"] is None


def test_no_passport_without_completion(client, sent):
    token, at = confirmed_contact(client, sent)
    client.post(f"/a/{at}", data={"action": "not_completed"})
    assert client.get(f"/api/contacts/{token}").json()["passport"] is None


def test_relay_link_brings_new_adult(client, sent):
    token, at = confirmed_contact(client, sent)
    client.post(f"/a/{at}", data={"action": "completed"})
    page = client.get(f"/a/{at}").text
    relay = re.search(r'value="(https://synama\.test/partner\?ref=[\w-]+)"', page).group(1)
    assert "wa.me" in page and "t.me/share" in page
    ref = relay.split("ref=")[1]

    form = client.get(f"/partner?ref={ref}").text
    assert "Вас пригласил коллега" in form and f'value="{ref}"' in form
    r = client.post("/partner", data={**PARTNER_FORM, "ref": ref})
    assert r.status_code == 200
    assert "эстафета от" in sent[-1][1]

    login(client)
    adults = client.get("/admin/adults").text
    assert "эстафета от: Тестовый взрослый" in adults and "пригласил коллег: 1" in adults
    assert "взрослых пришли по эстафете" in client.get("/admin").text


def test_unknown_ref_is_ignored(client):
    assert "Вас пригласил" not in client.get("/partner?ref=nope").text
    assert client.post("/partner", data={**PARTNER_FORM, "ref": "nope"}).status_code == 200


def test_poster_and_qr_source(client, sent):
    poster = client.get("/poster/hands-bakery")
    assert poster.status_code == 200
    assert "Здесь можно попробовать профессию" in poster.text and "мамандықты байқап" in poster.text
    assert "<svg" in poster.text and "ТЕСТОВЫЙ ПЛАКАТ" in poster.text
    assert client.get("/poster/nope").status_code == 404

    client.post("/api/contacts", json={"probe_id": "hands-bakery", "nickname": "Qr", "grade": 9, "source": "qr"})
    m = client.get("/api/admin/metrics", headers=ADMIN).json()
    assert m["by_source"]["qr"] == 1
    login(client)
    assert 'href="/poster/hands-bakery"' in client.get("/admin/probes").text
    assert "QR" in client.get("/admin/contacts").text


def test_adult_page_has_poster_link(client, sent):
    _, at = confirmed_contact(client, sent)
    assert "/poster/tech-site-bugs" in client.get(f"/a/{at}").text


def test_migration_of_old_database(tmp_path):
    """Живая база на сервере создана до новых колонок — миграция должна их добавить."""
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("""
    CREATE TABLE adults (id TEXT PRIMARY KEY, name TEXT NOT NULL, lang TEXT NOT NULL DEFAULT 'ru', contact_note TEXT,
      telegram_chat_id TEXT, link_code TEXT NOT NULL UNIQUE, consent_at TEXT, is_test INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL);
    CREATE TABLE contacts (id INTEGER PRIMARY KEY AUTOINCREMENT, probe_id TEXT NOT NULL, adult_id TEXT NOT NULL,
      nickname TEXT NOT NULL, grade INTEGER NOT NULL, lang TEXT NOT NULL, status TEXT NOT NULL,
      student_token TEXT NOT NULL UNIQUE, adult_token TEXT NOT NULL UNIQUE, adult_reply TEXT, student_feedback TEXT,
      student_liked INTEGER, notify_channel TEXT NOT NULL, is_test_probe INTEGER NOT NULL,
      is_demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
    INSERT INTO adults(id, name, link_code, created_at) VALUES ('a1', 'Old', 'code1', '2026-12-12');
    """)
    con.commit()
    con.close()
    db = Database(str(path))
    with db.connect() as c:
        cols = {r[1] for r in c.execute("PRAGMA table_info(contacts)")}
        assert {"passport_code", "adult_feedback", "completed_by", "source"} <= cols
        assert c.execute("SELECT ref_code FROM adults WHERE id = 'a1'").fetchone()[0]
    Database(str(path))  # повторный запуск не падает
    assert Settings  # импорт для единообразия фикстур
