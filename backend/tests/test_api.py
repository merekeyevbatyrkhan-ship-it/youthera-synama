import os
import re
import secrets

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

ADMIN = {"X-Admin-Token": "secret"}


@pytest.fixture
def sent():
    return []


@pytest.fixture
def make_client(tmp_path, sent):
    """Собрать приложение для теста; **extra — отличия от обычных настроек (например, trust_proxy_headers)."""
    apps = []

    def fake_sender(token, chat_id, text, button=None):
        sent.append((chat_id, text))
        return True

    def build(**extra):
        # TEST_DATABASE_URL=postgresql://... — прогнать те же тесты на Postgres, каждый в своей схеме.
        pg = os.getenv("TEST_DATABASE_URL")
        s = Settings(db_path=pg or str(tmp_path / f"t{len(apps)}.db"), db_schema=f"test_{secrets.token_hex(4)}",
                     frontend_dir=str(tmp_path / "none"),
                     public_base_url="https://synama.test", admin_token="secret",
                     telegram_bot_token="bot", telegram_bot_username="synama_bot",
                     telegram_team_chat_id="team", telegram_webhook_secret="hooksecret", **extra)
        app = create_app(s, sender=fake_sender)
        with app.state.catalog.db.connect() as c:  # у одного тестового взрослого подключён Telegram
            c.execute("UPDATE adults SET telegram_chat_id = '555' WHERE id = 'test-adult-05'")
        apps.append(app)
        return TestClient(app)

    yield build
    for app in apps:
        app.state.catalog.db.drop_schema()


@pytest.fixture
def client(make_client):
    return make_client()


def adult_token(text):
    return re.search(r"/a/([\w-]+)", text).group(1)


def test_full_scenario(client, sent):
    # 1. Первое действие без регистрации: выбрать интерес.
    r = client.get("/api/probes", params={"interest": "tech", "grade": 9, "lang": "kk"})
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 3 and all("where" not in i for i in items)
    assert items[0]["reasons"]

    # 2. Одна кнопка «Хочу попробовать» — только ник и класс.
    r = client.post("/api/contacts", json={"probe_id": "tech-site-bugs", "nickname": "Aru", "grade": 9, "lang": "kk"})
    assert r.status_code == 201, r.text
    data = r.json()
    token = data["student_token"]
    assert data["status"] == "requested" and data["notify_channel"] == "telegram"
    assert "where" not in data["probe"]  # адрес только после подтверждения
    chat_id, text = sent[-1]
    assert chat_id == "555" and "Aru" in text and "https://synama.test/a/" in text

    # 3. Взрослый открывает ссылку и подтверждает.
    at = adult_token(text)
    assert "Aru" in client.get(f"/a/{at}").text
    r = client.post(f"/a/{at}", data={"action": "confirm", "reply": "Суббота 11:00, офис студии"})
    assert r.status_code == 200

    # 4. Школьник видит подтверждение, место и ответ взрослого.
    v = client.get(f"/api/contacts/{token}", params={"lang": "ru"}).json()
    assert v["status"] == "confirmed" and v["adult_reply"].startswith("Суббота") and v["probe"]["where"]

    # 5. «Получилось?» → следующая рекомендация.
    r = client.post(f"/api/contacts/{token}/result", json={"done": True, "liked": True, "feedback": "Классно"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "completed" and body["next"]
    assert all(n["id"] != "tech-site-bugs" for n in body["next"])

    # 6. Взрослый приглашает снова.
    assert client.post(f"/a/{at}", data={"action": "repeat"}).status_code == 200

    m = client.get("/api/admin/metrics", headers=ADMIN).json()
    assert m["all_including_test"]["confirmed"] == 1
    assert m["all_including_test"]["repeat_invited"] == 1
    assert m["real"]["confirmed"] == 0  # тестовые пробы не засчитываются в реальную метрику


def test_manual_channel_when_adult_has_no_telegram(client, sent):
    r = client.post("/api/contacts", json={"probe_id": "hands-bakery", "nickname": "Dana", "grade": 9})
    assert r.json()["notify_channel"] == "manual"
    assert sent[-1][0] == "team"
    items = client.get("/api/admin/contacts", headers=ADMIN).json()["items"]
    assert items[0]["adult_link"].startswith("https://synama.test/a/")


def test_rejects_personal_data(client):
    for nick in ("87011234567", "aru@mail.kz", "t.me/aru"):
        r = client.post("/api/contacts", json={"probe_id": "hands-bakery", "nickname": nick, "grade": 9})
        assert r.status_code == 400 and r.json()["error"] == "no_personal_data"


def test_grade_and_capacity(client):
    r = client.post("/api/contacts", json={"probe_id": "tech-sales-table", "nickname": "Kid", "grade": 8})
    assert r.json()["error"] == "grade_not_allowed"
    ok = client.post("/api/contacts", json={"probe_id": "people-hotel-desk", "nickname": "One", "grade": 10})
    assert ok.status_code == 201
    full = client.post("/api/contacts", json={"probe_id": "people-hotel-desk", "nickname": "Two", "grade": 10})
    assert full.status_code == 409 and full.json()["error"] == "probe_full"
    ids = [i["id"] for i in client.get("/api/probes", params={"interest": "people", "grade": 10, "limit": 10}).json()["items"]]
    assert "people-hotel-desk" not in ids


def test_invalid_transitions(client, sent):
    token = client.post("/api/contacts", json={"probe_id": "tech-site-bugs", "nickname": "Aru", "grade": 9}).json()["student_token"]
    # Нельзя отметить результат, пока взрослый не подтвердил.
    r = client.post(f"/api/contacts/{token}/result", json={"done": True})
    assert r.status_code == 409
    at = adult_token(sent[-1][1])
    assert client.post(f"/a/{at}", data={"action": "repeat"}).status_code == 409
    client.post(f"/a/{at}", data={"action": "decline"})
    assert client.post(f"/a/{at}", data={"action": "confirm", "reply": "Суббота 11:00"}).status_code == 409


def test_admin_protected_and_manual_confirmation(client):
    assert client.get("/api/admin/metrics").status_code == 403
    client.post("/api/contacts", json={"probe_id": "hands-bakery", "nickname": "Dana", "grade": 9})
    cid = client.get("/api/admin/contacts", headers=ADMIN).json()["items"][0]["id"]
    r = client.post(f"/api/admin/contacts/{cid}/status", headers=ADMIN,
                    json={"status": "confirmed", "note": "Пекарь подтвердил по телефону, скрин 13.12"})
    assert r.status_code == 200
    csv_text = client.get("/api/admin/contacts.csv", headers=ADMIN).text
    assert "скрин 13.12" in csv_text


def test_erase(client):
    token = client.post("/api/contacts", json={"probe_id": "tech-talk-developer", "nickname": "Aru", "grade": 9}).json()["student_token"]
    assert client.delete(f"/api/contacts/{token}").json() == {"erased": True}
    v = client.get(f"/api/contacts/{token}").json()
    assert v["nickname"] == "—" and v["status"] == "cancelled"
    # Ограничения частоты проверяются в test_rate_limits.py.


def test_meta_bilingual(client):
    kk = client.get("/api/meta", params={"lang": "kk"}).json()
    assert kk["city"] == "Орал" and kk["interests"][0]["label"] == "Қолмен жасау"
