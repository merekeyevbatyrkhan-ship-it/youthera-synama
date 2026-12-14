"""Сценарии школьника, локализация, приватность и публичный каталог."""
import csv
import io
from test_api import ADMIN, adult_token, client, make_client, sent  # noqa: F401
from test_matching import probe
from test_review_fixes import real_probe
from app.matching import MatchQuery, match
from app import adult_page, partner, i18n


def request(client, nick="Орал"):
    return client.post("/api/contacts", json={"nickname": nick, "grade": 9, "probe_id": "tech-site-bugs"})


def test_public_catalog_does_not_hide_an_available_real_alternative(client):
    _, pid = real_probe(client)
    r = client.get("/api/probes?interest=tech&grade=9&lang=kk").json()
    assert len(r["items"]) == 3
    assert r["real_elsewhere"][0]["id"] == pid
    assert all(i["is_test"] for i in r["items"])
    assert all(2 <= len(i["reasons"]) <= 3 and "where" not in i for i in r["items"] + r["real_elsewhere"])
    assert not client.get("/api/probes?interest=tech&grade=7").json()["real_elsewhere"]
    assert not client.get("/api/probes?interest=hands&grade=9").json()["real_elsewhere"]


def test_distinct_mentors_first():
    candidates = [probe("one"), probe("two"), probe("three"), probe("four", adult="b", hours=3)]
    ranked = match(candidates, MatchQuery("hands", 9), {})
    assert len(ranked) == 3 and ranked[1]["probe"]["adult_id"] == "b"


def test_private_pages_and_invalid_replies(client, sent):
    record = request(client).json()
    path = "/a/" + adult_token(sent[-1][1])
    for url in (path, "/admin/login", "/api/contacts/" + record["student_token"], "/partner"):
        response = client.get(url)
        assert response.status_code == 200
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert "no-store" in response.headers["cache-control"]
    for reply in ("Встреча в 15:00, тел. 87001234567", "пишите наставнику mentor@example.org"):
        assert client.post(path, data={"action": "confirm", "reply": reply}).status_code == 400
    assert client.post(path, data={"action": "confirm", "reply": "В субботу в 12:00, в холле"}).status_code == 200
    assert client.post(path, data={"action": "completed", "adult_feedback": "mail@example.org"}).status_code == 400


def test_admin_evidence_and_export(client):
    request(client, "=1+1")
    rec = client.get("/api/admin/contacts", headers=ADMIN).json()["items"][0]
    url = f"/api/admin/contacts/{rec['id']}/status"
    assert client.post(url, headers=ADMIN, json={"status": "confirmed", "note": "     "}).status_code >= 400
    assert client.post(url, headers=ADMIN, json={"status": "confirmed", "note": "скрин 12.12"}).status_code == 200
    export = client.get("/api/admin/contacts.csv", headers=ADMIN)
    row = next(csv.DictReader(io.StringIO(export.text.lstrip("\ufeff"))))
    assert row["student"] == "'=1+1" and row["confirmed_at"] and row["confirmed_by"]
    assert "forwarded_at" in row


def test_nickname_must_have_visible_characters(client):
    assert request(client, "  ").status_code >= 400
    assert request(client, " я  ").status_code >= 400


def test_empty_webhook_secret_disables_webhook(client):
    from app.config import Settings
    from app.main import create_app
    from fastapi.testclient import TestClient
    import tempfile
    with tempfile.TemporaryDirectory() as root:
        app = create_app(Settings(db_path=root + "/tg.db", telegram_bot_token="test", seed_test_data=False),
                         sender=lambda *args: False)
        res = TestClient(app).post("/api/telegram/webhook/hook",
                                   headers={"X-Telegram-Bot-Api-Secret-Token": "hook"}, json={})
        assert res.status_code == 403


def test_server_translation_keys():
    for lang_map in (adult_page.T, partner.T, i18n.TEXTS):
        assert lang_map["ru"].keys() == lang_map["kk"].keys()

def test_outdated_public_probe_stops_delivery(client, sent):
    card = client.get("/api/probes/tech-site-bugs?lang=kk").json()
    p = client.app.state.catalog.get(card["id"])
    p["kk"]["title"] += " 2"
    client.app.state.catalog.save_probe(p, p["adult_id"], "active", True, probe_id=p["id"])
    body = {"nickname": "Aru", "grade": 9, "probe_id": p["id"], "revision": card["revision"]}
    rejected = client.post("/api/contacts", json=body)
    assert rejected.status_code == 409 and rejected.json()["error"] == "probe_changed"
    assert not sent
    body["revision"] = client.get("/api/probes/tech-site-bugs?lang=ru").json()["revision"]
    assert client.post("/api/contacts", json=body).status_code == 201 and sent
