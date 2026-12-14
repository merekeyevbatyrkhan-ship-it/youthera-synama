"""Что входит в «реальные подтверждённые контакты». Только временная база и имитация Telegram."""
import pytest

from app.probes import ProbeDataError
from test_api import ADMIN, client, make_client, sent  # noqa: F401 — фикстуры
from test_review_fixes import REAL_PROBE, real_probe


def metrics(client):
    return client.get("/api/admin/metrics", headers=ADMIN).json()


def confirmed(client, probe_id, nick="Ару", demo=False):
    service = client.app.state.service
    created = service.create(probe_id, nick, 9, "ru", is_demo=demo)
    row = service.by_id(created["contact_id"])
    service.transition(row, "confirmed", "adult", adult_reply="В 11 утра в студии")
    return service.by_id(row["id"])


def test_test_probe_never_counts(client):
    """Даже с ответом наставника тестовая проба не входит в показатель."""
    confirmed(client, "hands-bakery")
    m = metrics(client)
    assert m["all_including_test"]["confirmed"] == 1
    assert m["real"]["confirmed"] == 0


def test_demo_request_never_counts(client):
    """Учебный запрос команды к реальному наставнику исключён."""
    _, probe = real_probe(client)
    confirmed(client, probe, demo=True)
    m = metrics(client)
    assert m["all_including_test"]["confirmed"] == 1
    assert m["real"]["requests"] == m["real"]["confirmed"] == 0


def test_no_consent_no_real_probe(client):
    """Без согласия наставника нельзя включить реальную пробу."""
    cat = client.app.state.catalog
    adult = cat.create_adult("Наставник", consent=False)
    with pytest.raises(ProbeDataError):
        cat.save_probe(REAL_PROBE, adult, "active", is_test=False)
    assert not any(p["adult_id"] == adult for p in cat.all())
    assert metrics(client)["real"]["requests"] == 0


def test_completed_without_confirmation_event(client):
    """Одной смены статуса без события подтверждения недостаточно."""
    _, probe = real_probe(client)
    service = client.app.state.service
    created = service.create(probe, "Ару", 9, "ru")
    with service.db.connect() as db:
        db.execute("UPDATE contacts SET status = 'completed' WHERE id = ?", (created["contact_id"],))
    assert metrics(client)["real"]["confirmed"] == 0


def test_admin_transition_requires_evidence(client):
    """Пустая заметка, пробелы или телефон вместо доказательства не проходят."""
    _, probe = real_probe(client)
    cid = client.app.state.service.create(probe, "Ару", 9, "ru")["contact_id"]
    for note in ("", "ок", "    ", "Телефон 87000000000", "https://example.org"):
        fields = {"status": "confirmed", "note": note}
        r = client.post(f"/api/admin/contacts/{cid}/status", headers=ADMIN, json=fields)
        assert r.status_code in (400, 422)
        r = client.post(f"/admin/contacts/{cid}/status", headers=ADMIN, data=fields, follow_redirects=False)
        assert "error" in r.headers["location"]
    assert metrics(client)["real"]["confirmed"] == 0


def test_unique_adults_not_probe_count(client):
    """Две пробы одного и того же наставника дают два контакта, но одного взрослого."""
    adult, probe = real_probe(client)
    other = client.app.state.catalog.save_probe(REAL_PROBE, adult, "active", is_test=False)
    confirmed(client, probe)
    confirmed(client, other, "Дана")
    m = metrics(client)["real"]
    assert m["confirmed"] == m["unique_students_confirmed"] == 2
    assert m["unique_adults_confirmed"] == 1


def test_erased_same_grade(client):
    """Два удалённых ника одного класса сливаются в одну пару. Контактов по-прежнему два."""
    # Текущее поведение. Решение команды: ⚠️ КОМАНДЕ.
    _, probe = real_probe(client)
    for nick in ("Ару", "Дана"):
        row = confirmed(client, probe, nick)
        client.app.state.service.erase(row)
    m = metrics(client)["real"]
    assert m["confirmed"] == 2
    assert m["unique_students_confirmed"] == 1
    assert "Обезличено после подтверждения: 2" in client.get("/admin", headers=ADMIN).text


def test_revoked_consent_excludes_earlier_confirmation(client):
    """После отзыва согласия прежнее подтверждение остаётся только в общем журнале."""
    # Текущее поведение. Решение команды: ⚠️ КОМАНДЕ.
    adult, probe = real_probe(client)
    confirmed(client, probe)
    assert metrics(client)["real"]["confirmed"] == 1
    client.app.state.catalog.update_adult(adult, "Наставник", "ru", None, None, False)
    m = metrics(client)
    assert m["real"]["confirmed"] == 0
    assert m["all_including_test"]["confirmed"] == 1
    assert "Настоящая проба" not in client.get("/admin/jury", headers=ADMIN).text
