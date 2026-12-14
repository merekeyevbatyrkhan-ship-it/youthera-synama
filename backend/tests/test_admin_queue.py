"""Очередь команды, ручная пересылка, доказательства и обезличенный отчёт."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from test_api import ADMIN, client, make_client, sent  # noqa: F401 — фикстуры
from test_metric_integrity import confirmed, metrics
from test_partner_admin import PARTNER_FORM, login
from test_review_fixes import REAL_PROBE, real_probe


def page(client, path="/admin"):
    response = client.get(path, headers=ADMIN)
    assert response.status_code == 200
    return response.text


def test_restricted_pages_and_actions(client):
    for path in ("/admin/jury", "/admin/contacts/1/demo", "/admin/contacts/1/forwarded"):
        method = "GET" if path.endswith("jury") else "POST"
        result = client.request(method, path, follow_redirects=False)
        assert result.status_code == 303 and result.headers["location"] == "/admin/login"


def test_unconfigured_team_and_webhook(tmp_path, monkeypatch):
    def should_not_send(*args):
        raise AssertionError("нет секрета вебхука")
    monkeypatch.setattr("app.bot.set_webhook", should_not_send)
    config = Settings(db_path=str(tmp_path / "local.db"), public_base_url="https://synama.test",
                      admin_token="secret", telegram_bot_token="bot", seed_test_data=False)
    with TestClient(create_app(config, sender=should_not_send)) as local:
        login(local)
        body = page(local)
        assert "TELEGRAM_TEAM_CHAT_ID" in body and "TELEGRAM_WEBHOOK_SECRET" in body
        assert "Нет активных реальных проб" in body
        assert 'action="/admin/telegram/webhook"' not in body
        local.post("/admin/telegram/webhook")


def test_unreviewed_partner_and_missing_telegram(client):
    assert "Всё сделано" in page(client)
    client.post("/partner", data=PARTNER_FORM)
    body = page(client)
    assert PARTNER_FORM["ru_title"] in body
    assert "Подключить Telegram" in body and PARTNER_FORM["name"] in body
    assert "Тестовый взрослый" not in body


def test_manual_forwarding_not_a_confirmation(client, sent):
    _, probe = real_probe(client)
    service = client.app.state.service
    created = service.create(probe, "Дана", 9, "ru")
    cid = created["contact_id"]
    login(client)
    initial = metrics(client)
    before = len(sent)
    assert "Скопировать сообщение" in page(client)
    assert f"/admin/contacts#contact-{cid}" in page(client)
    for note in ("", "WhatsApp 13.12"):
        r = client.post(f"/admin/contacts/{cid}/forwarded", data={"note": note})
        assert r.status_code == 200
    row = service.admin_list()[0]
    assert [e["actor"] for e in row["events"] if e["status"] == "forwarded"] == ["admin", "admin"]
    assert row["status"] == "requested" and row["notify_channel"] == "manual"
    assert metrics(client) == initial and len(sent) == before
    assert "Скопировать сообщение" not in page(client)
    journal = page(client, "/admin/contacts")
    assert "Переслано вручную" in journal and "WhatsApp 13.12" in journal
    assert "WhatsApp 13.12" in page(client, "/api/admin/contacts.csv")


def test_forwarding_requires_manual_and_pending(client):
    _, probe = real_probe(client)
    service = client.app.state.service
    tg = service.create("tech-site-bugs", "Дана", 9, "ru")["contact_id"]
    done = confirmed(client, probe)["id"]
    for cid in (tg, done):
        r = client.post(f"/admin/contacts/{cid}/forwarded", headers=ADMIN, follow_redirects=False)
        assert r.status_code == 303 and "error" in r.headers["location"]
    assert all(e["status"] != "forwarded" for c in service.admin_list() for e in c["events"])


def test_aged_queue_by_request_and_confirmation_time(client):
    _, probe = real_probe(client)
    service = client.app.state.service
    requested = service.create(probe, "Дана", 9, "ru")
    accepted = confirmed(client, probe)
    old = (datetime.now(timezone.utc) - timedelta(hours=49)).isoformat()
    with service.db.connect() as db:
        db.execute("UPDATE contacts SET created_at = ?", (old,))
    body = page(client)
    assert "Без ответа больше суток" in body and "Уточнить итог" not in body
    assert f'/admin/contacts#contact-{requested["contact_id"]}' in body
    with service.db.connect() as db:
        db.execute("UPDATE contact_events SET at = ? WHERE status = 'confirmed'", (old,))
    assert "Уточнить итог" in page(client)
    service.transition(accepted, "completed", "adult")
    assert "Уточнить итог" not in page(client)


def test_demo_must_have_evidence_and_cannot_be_reversed(client):
    _, probe = real_probe(client)
    cid = confirmed(client, probe)["id"]
    login(client)
    path = f"/admin/contacts/{cid}/demo"
    for note in (" ", "https://example.org"):
        r = client.post(path, data={"note": note}, follow_redirects=False)
        assert "error" in r.headers["location"]
    assert metrics(client)["real"]["confirmed"] == 1
    for _ in range(2):
        client.post(path, data={"note": "Репетиция команды"})
    assert metrics(client)["real"]["confirmed"] == 0
    assert metrics(client)["all_including_test"]["confirmed"] == 1
    row = client.app.state.service.admin_list()[0]
    assert row["is_demo"] and row["status"] == "confirmed"
    assert "Демо-заявок к реальным пробам: 1" in page(client)
    assert [e["note"] for e in row["events"] if e["status"] == "demo"] == ["Репетиция команды"]
    assert "Настоящая проба" not in page(client, "/admin/jury")


def test_duplicate_and_burst_only_warn(client):
    cat = client.app.state.catalog
    adult, _ = real_probe(client)
    probe = cat.save_probe({**REAL_PROBE, "capacity": 5}, adult, "active", False)
    for nick in ("Ару", "ару", "Дана", "Жан"):
        client.app.state.service.create(probe, nick, 9, "ru")
    body = page(client)
    assert "Повторяется ник" in body and "4 заявки за 10 минут" in body
    assert metrics(client)["real"]["requests"] == 4


def test_report_matches_metric_and_omits_private_fields(client):
    cat = client.app.state.catalog
    adult, probe = real_probe(client)
    row = confirmed(client, probe, "ПриватныйНик")
    client.app.state.service.transition(row, "completed", "adult")
    confirmed(client, probe, "ПриватныйНик2", demo=True)
    confirmed(client, "tech-site-bugs", "ПриватныйНик3")
    cat.update_adult(adult, "Наставник Тестов", "ru", "ЗакрытыйКонтакт", "987", True)
    confirmed(client, probe, "Третий")
    other = cat.save_probe(REAL_PROBE, adult, "active", False)
    service = client.app.state.service
    cid = service.create(other, "Четвёртый", 9, "ru")["contact_id"]
    service.transition(service.by_id(cid), "confirmed", "admin", note="Закрытая заметка")
    report = page(client, "/admin/jury")
    assert report.count("Настоящая проба") == metrics(client)["real"]["confirmed"] == 3
    assert "Страница наставника · Telegram" in report and "Страница наставника · вручную" in report
    assert "Команда по доказательству" in report and "Паспорт выдан" in report
    for private in ("ПриватныйНик", "Третий", "Четвёртый", "Наставник Тестов", "ЗакрытыйКонтакт",
                    "Закрытая заметка", "/a/", "/v/", row["adult_token"]):
        assert private not in report
    assert "Закрытая заметка" in page(client, "/admin/contacts")


def test_one_time_telegram_link_only_for_consenting_unlinked_adult(client):
    catalog = client.app.state.catalog
    aid = catalog.create_adult("Айгерим", "kk", consent=False)
    original = catalog.get_adult(aid)["link_code"]
    assert original not in page(client, "/admin/adults")
    catalog.update_adult(aid, "Айгерим", "kk", None, None, True)
    invitation = page(client, "/admin/adults")
    assert original in invitation and "Скопировать ссылку для подключения" in invitation
    assert "Сәлеметсіз бе!" in invitation
    catalog.link_telegram(original, "456")
    connected = page(client, "/admin/adults")
    assert original not in connected and catalog.get_adult(aid)["link_code"] not in connected


def test_revoked_consent_cannot_be_bypassed_by_activation(client):
    adult, probe = real_probe(client)
    client.app.state.catalog.update_adult(adult, "Наставник", "ru", None, None, False)
    result = client.post(f"/admin/probes/{probe}/action", headers=ADMIN, data={"action": "activate"},
                         follow_redirects=False)
    assert result.status_code == 303 and "err=real" in result.headers["location"]
    assert client.app.state.catalog.get(probe)["status"] == "hidden"


def test_invalid_forwarding_note_does_not_leave_queue(client):
    _, probe = real_probe(client)
    service = client.app.state.service
    cid = service.create(probe, "Ару", 9, "ru")["contact_id"]
    for note in ("контакт example@example.org", "а" * 301):
        response = client.post(f"/admin/contacts/{cid}/forwarded", headers=ADMIN,
                               data={"note": note}, follow_redirects=False)
        assert "error=note" in response.headers["location"]
    assert "Скопировать сообщение" in page(client)
    assert all(e["status"] != "forwarded" for e in service.admin_list()[0]["events"])


def test_report_hides_contact_details_in_mistyped_title(client):
    adult, probe = real_probe(client)
    form = {**REAL_PROBE, "ru": {**REAL_PROBE["ru"], "title": "Студия example@example.org"}}
    client.app.state.catalog.save_probe(form, adult, "active", False, probe_id=probe)
    confirmed(client, probe)
    report = page(client, "/admin/jury")
    assert "example@example.org" not in report
    assert "Название скрыто" in report
