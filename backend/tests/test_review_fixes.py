"""Исправления по внешней проверке: честная доставка, достоверная метрика, места, время встречи."""
from datetime import datetime, timedelta, timezone

from test_api import ADMIN, adult_token, client, make_client, sent  # noqa: F401 — фикстуры
from test_partner_admin import login

REAL_PROBE = {
    "interests": ["hands"], "format": "task", "duration_hours": 1, "min_grade": 8, "max_grade": 11,
    "capacity": 2, "district": "center", "skills": ["design"],
    "ru": {"title": "Настоящая проба", "what_to_do": "Сделать открытку.", "success": "Открытка готова.",
           "adult_role": "дизайнер", "org": "Студия"},
}


def real_probe(client, consent=True):
    cat = client.app.state.catalog
    adult_id = cat.create_adult("Айгерим", "ru", consent=consent)
    if not consent:  # без согласия реальную пробу создать нельзя — создаём тестовую
        return adult_id, cat.save_probe(REAL_PROBE, adult_id, "active", is_test=True, probe_id="real-1")
    return adult_id, cat.save_probe(REAL_PROBE, adult_id, "active", is_test=False, probe_id="real-1")


def test_student_sees_honest_delivery(client, sent):
    # test-adult-05 подключён к Telegram, остальные тестовые взрослые — нет.
    tg = client.post("/api/contacts", json={"probe_id": "tech-site-bugs", "nickname": "Aru", "grade": 9}).json()
    manual = client.post("/api/contacts", json={"probe_id": "hands-bakery", "nickname": "Aru", "grade": 9}).json()
    assert tg["notify_channel"] == "telegram" and manual["notify_channel"] == "manual"
    assert client.get(f"/api/contacts/{manual['student_token']}").json()["delivery"] == "manual"
    assert client.get(f"/api/contacts/{tg['student_token']}").json()["delivery"] == "telegram"


def test_test_adult_probe_cannot_become_real(client):
    login(client)
    r = client.post("/admin/probes/hands-bakery/action", data={"action": "real"}, follow_redirects=False)
    assert r.headers["location"].endswith("err=real")
    assert client.app.state.catalog.get("hands-bakery")["is_test"] is True
    assert "только проба реального взрослого" in client.get("/admin/probes?err=real").text


def test_withdrawn_consent_hides_real_probe(client, sent):
    adult_id, probe_id = real_probe(client)
    items = client.get("/api/probes", params={"interest": "hands", "grade": 9}).json()["items"]
    assert items[0]["id"] == probe_id  # реальная проба впереди тестовых

    login(client)
    client.post("/admin/adults/save", data={"id": adult_id, "name": "Айгерим", "lang": "ru"})  # без галочки согласия
    ids = [i["id"] for i in client.get("/api/probes", params={"interest": "hands", "grade": 9}).json()["items"]]
    assert probe_id not in ids
    r = client.post("/api/contacts", json={"probe_id": probe_id, "nickname": "Aru", "grade": 9})
    assert r.status_code == 404


def test_real_metric_needs_real_adult_with_consent(client, sent):
    adult_id, probe_id = real_probe(client)
    client.post("/api/contacts", json={"probe_id": probe_id, "nickname": "Aru", "grade": 9})
    at = adult_token(sent[-1][1])
    client.post(f"/a/{at}", data={"action": "confirm", "reply": "Суббота 11:00, студия"})
    assert client.get("/api/admin/metrics", headers=ADMIN).json()["real"]["confirmed"] == 1

    # Если взрослого переметить тестовым, его контакты из реальной метрики уходят.
    with client.app.state.catalog.db.connect() as c:
        c.execute("UPDATE adults SET is_test = 1 WHERE id = ?", (adult_id,))
    assert client.get("/api/admin/metrics", headers=ADMIN).json()["real"]["confirmed"] == 0


def test_confirm_requires_time_and_place(client, sent):
    r = client.post("/api/contacts", json={"probe_id": "tech-site-bugs", "nickname": "Aru", "grade": 9}).json()
    at = adult_token(sent[-1][1])
    page = client.post(f"/a/{at}", data={"action": "confirm", "reply": " "})
    assert page.status_code == 400 and "день, время и место" in page.text
    assert client.get(f"/api/contacts/{r['student_token']}").json()["status"] == "requested"


def test_stale_request_frees_the_place(client, sent):
    _, probe_id = real_probe(client)  # 2 места
    for nick in ("Aru", "Dana"):
        client.post("/api/contacts", json={"probe_id": probe_id, "nickname": nick, "grade": 9})
    assert client.post("/api/contacts", json={"probe_id": probe_id, "nickname": "Ilya", "grade": 9}).status_code == 409

    old = (datetime.now(timezone.utc) - timedelta(hours=80)).replace(microsecond=0).isoformat()
    with client.app.state.catalog.db.connect() as c:
        c.execute("UPDATE contacts SET created_at = ? WHERE probe_id = ? AND nickname = 'Aru'", (old, probe_id))
    assert client.post("/api/contacts", json={"probe_id": probe_id, "nickname": "Ilya", "grade": 9}).status_code == 201
