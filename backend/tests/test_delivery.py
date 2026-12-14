"""Доставка, отмена, отзыв согласия и срок хранения. Все уведомления перехвачены."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.contacts import ContactError
from app.probes import ProbeDataError, localize
from test_api import adult_token, client, make_client, sent  # noqa: F401 — фикстуры
from test_review_fixes import real_probe


def request(client, probe="tech-site-bugs", nick="Aru"):
    response = client.post("/api/contacts", json={"probe_id": probe, "nickname": nick, "grade": 9})
    assert response.status_code == 201
    return response.json()


@pytest.mark.parametrize("missing_chat", [True, False])
def test_manual_alert_unavailable_then_forwarded(client, sent, missing_chat):
    service = client.app.state.service
    if missing_chat:
        service.notifier.team_chat_id = ""
    else:
        service.notifier.sender = lambda *_: False
    v = request(client, "hands-bakery")
    assert v["notify_channel"] == "manual" and v["delivery"] == "unavailable"
    path = "/api/contacts/" + v["student_token"]
    assert client.get(path).json()["delivery"] == "unavailable"
    contact = service.admin_list()[0]
    assert contact["delivery"] == "unavailable" and contact["adult_message"]
    before = service.metrics()
    service.mark_forwarded(contact["id"])
    assert client.get(path).json()["delivery"] == "forwarded"
    assert service.admin_list()[0]["delivery"] == "forwarded"
    assert service.metrics() == before


@pytest.mark.parametrize("lang, button, cancel", [
    ("ru", "Ответить на запрос", "отмен"),
    ("kk", "Сұранысқа жауап беру", "бас тарт"),
])
def test_short_request_and_cancel_message(client, lang, button, cancel):
    state = client.app.state
    state.catalog.update_adult("test-adult-05", "Тест", lang, "личный адрес", "555", True)
    messages = []
    state.service.notifier.sender = lambda _, chat, msg, key: messages.append((chat, msg, key)) or True
    v = request(client)
    chat, text, key = messages[0]
    assert chat == "555" and key[0] == button and key[1] in text
    assert len(text.splitlines()) <= 5 and "Aru" in text and "9" in text and "Сынама" in text
    assert "личный адрес" not in text and v["student_token"] not in text
    path = "/api/contacts/" + v["student_token"] + "/cancel"
    assert client.post(path).json()["status"] == "cancelled"
    assert messages[1][0] == chat and "Aru" in messages[1][1] and cancel in messages[1][1]
    assert "/a/" not in messages[1][1]
    assert client.post(path).status_code == 409
    assert len(messages) == 2


@pytest.mark.parametrize("stage", ["waiting", "forwarded", "confirmed"])
def test_manual_cancel_only_when_mentor_has_the_request(client, sent, stage):
    v = request(client, "hands-bakery")
    if stage == "forwarded":
        service = client.app.state.service
        service.mark_forwarded(service.admin_list()[0]["id"])
    if stage == "confirmed":
        token = adult_token(sent[0][1])
        client.post(f"/a/{token}", data={"action": "confirm", "reply": "Суббота 11:00, студия"})
    assert len(sent) == 1
    assert client.post("/api/contacts/" + v["student_token"] + "/cancel").status_code == 200
    if stage == "waiting":
        assert len(sent) == 1
    else:
        assert len(sent) == 2 and sent[-1][0] == "team" and "отмен" in sent[-1][1]


def test_network_failure_cannot_roll_back_cancel(client):
    v = request(client)

    def timeout(*args):
        raise TimeoutError()

    client.app.state.service.notifier.sender = timeout
    path = "/api/contacts/" + v["student_token"]
    assert client.post(path + "/cancel").status_code == 200
    assert client.get(path).json()["status"] == "cancelled"


def test_erase_notifies_mentor_without_nickname(client, sent):
    v = request(client)
    path = "/api/contacts/" + v["student_token"]
    assert client.delete(path).status_code == 200
    assert len(sent) == 2 and sent[-1][0] == "555" and "Aru" not in sent[-1][1]
    assert client.get(path).json()["erased"] is True
    client.delete(path)
    assert len(sent) == 2


def test_consent_withdrawal_closes_unfinished_requests(client, sent):
    aid, pid = real_probe(client)
    state = client.app.state
    waiting = request(client, pid)
    assert client.get("/api/probes/" + pid + "?lang=kk").json()["fallback_lang"] == "ru"
    assert waiting["probe"]["fallback_lang"] is None
    confirmed = request(client, pid, "Dina")
    token = adult_token(sent[-1][1])
    client.post(f"/a/{token}", data={"action": "confirm", "reply": "Суббота 11:00, студия"})
    state.catalog.update_adult(aid, "Тест", "ru", None, None, False)
    for v in (waiting, confirmed):
        view = client.get("/api/contacts/" + v["student_token"]).json()
        assert view["status"] == "cancelled" and "согласие" in view["status_label"]
        assert "where" not in view["probe"] and not view["adult_reply"]
    assert all(c["events"][-1]["actor"] == "system" for c in state.service.admin_list())
    with pytest.raises(ProbeDataError):
        state.catalog.set_status(pid, "active")


def test_purge_revokes_passport_and_feedback_once(client, sent):
    s = client.app.state.service
    v = request(client)
    path = "/api/contacts/" + v["student_token"]
    adult_path = "/a/" + adult_token(sent[0][1])
    client.post(adult_path, data={"action": "confirm", "reply": "Суббота 11:00, студия"})
    client.post(adult_path, data={"action": "completed", "adult_feedback": "Успех"})
    client.post(path + "/result", json={"done": True, "liked": False, "feedback": "Мой опыт"})
    view = client.get(path).json()
    assert view["student_liked"] is False and view["erased"] is False
    passport_path = "/v/" + view["passport"]["code"]
    assert client.get(passport_path).status_code == 200
    with s.db.connect() as c:
        c.execute("UPDATE contacts SET created_at = '2020-01-01T00:00:00+00:00'")
    assert s.purge_old(90) == 1
    assert s.purge_old(90) == 0
    assert client.get(passport_path).status_code == 404
    view = client.get(path).json()
    assert view["erased"] and view["nickname"] == "—"
    assert "where" not in view["probe"]
    assert not any(view[k] for k in ("student_feedback", "adult_feedback", "passport", "adult_reply"))
    assert s.admin_list()[0]["events"][-1]["actor"] == "system"
    assert client.post(path + "/result", json={"done": True, "feedback": "Позже"}).status_code == 409


def test_one_last_slot_cannot_be_reserved_twice(client):
    s = client.app.state.service
    ready = Barrier(2)

    def submit(nick):
        ready.wait(timeout=5)
        try:
            s.create("people-hotel-desk", nick, 10, "ru")
            return "created"
        except ContactError as e:
            return e.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(submit, ("Aru", "Dina"))) == ["created", "probe_full"]
    assert s.active_load()["people-hotel-desk"] == 1


def test_reused_slot_cannot_be_confirmed_late(client):
    service = client.app.state.service
    pid = "people-hotel-desk"  # одно место
    first = service.create(pid, "Aru", 10, "ru")
    with service.db.connect() as db:
        db.execute("UPDATE contacts SET created_at = '2020-01-01T00:00:00+00:00'")
    second = service.create(pid, "Dina", 10, "ru")
    old = service.by_id(first["contact_id"])
    with pytest.raises(ContactError, match="probe_full"):
        service.transition(old, "confirmed", "adult")
    late = client.post("/a/" + old["adult_token"],
                       data={"action": "confirm", "reply": "В 16:00 в холле"})
    assert late.status_code == 409 and "Свободных мест" in late.text
    assert service.by_id(first["contact_id"])["status"] == "requested"
    service.transition(service.by_id(second["contact_id"]), "cancelled", "student")
    service.transition(old, "confirmed", "adult")
    assert service.active_load()[pid] == 1


def test_erasure_prevents_resubmission_even_with_stale_contact(client):
    service = client.app.state.service
    v = request(client)
    token = v["student_token"]
    service.transition(service.by_student_token(token), "confirmed", "adult")
    service.student_result(service.by_student_token(token), True, True, "Понравилось")
    before = service.by_student_token(token)
    service.erase(before)
    service.erase(before)
    with pytest.raises(ContactError, match="transition_not_allowed"):
        service.student_result(before, True, True, "Нельзя сохранить")
    with pytest.raises(ContactError, match="transition_not_allowed"):
        service.transition(before, "repeat_invited", "adult")
    after = service.by_student_token(token)
    assert after["student_liked"] is None and after["student_feedback"] is None
    assert sum(e["status"] == "erased" for e in service.admin_list()[0]["events"]) == 1


def test_admin_list_loads_catalog_once(client, monkeypatch):
    service = client.app.state.service
    request(client)
    request(client, "hands-bakery")

    def no_single_query(*args):
        pytest.fail("Загрузка каталога по одной пробе на заявку")

    monkeypatch.setattr(service.catalog, "get", no_single_query)
    rows = service.admin_list()
    assert len(rows) == 2 and all(row["adult_message"] for row in rows)


def test_demo_event_only_once(client):
    service = client.app.state.service
    _, pid = real_probe(client)
    cid = service.create(pid, "Dina", 9, "ru")["contact_id"]
    service.mark_demo(cid, "Репетиция команды")
    with pytest.raises(ContactError) as err:
        service.mark_demo(cid, "Повторная отметка")
    assert err.value.status == 409
    contact = service.admin_list()[0]
    assert contact["status"] == "requested" and contact["is_demo"]
    assert [e["note"] for e in contact["events"] if e["status"] == "demo"] == ["Репетиция команды"]
    assert service.metrics()["real"]["requests"] == 0


def test_partial_translation_is_visible_only_for_public_fields(client):
    probe = client.app.state.catalog.get("tech-site-bugs")
    probe["ru"]["where"] = "Место встречи"
    probe["kk"]["where"] = ""
    assert localize(probe, "kk", include_where=False)["fallback_lang"] is None
    assert localize(probe, "kk", include_where=True)["fallback_lang"] == "ru"
    probe["kk"]["success"] = ""
    translated = localize(probe, "kk", include_where=False)
    assert translated["fallback_lang"] == "ru" and translated["success"] == probe["ru"]["success"]


def test_withdrawal_before_dispatch_stops_message(client, sent, monkeypatch):
    adult, probe = real_probe(client)
    catalog = client.app.state.catalog
    catalog.update_adult(adult, "Тест", "ru", None, "111", True)
    get_adult = catalog.get_adult

    def withdraw(adult_id):
        catalog.update_adult(adult_id, "Тест", "ru", None, "111", False)
        return get_adult(adult_id)

    monkeypatch.setattr(catalog, "get_adult", withdraw)
    result = request(client, probe)
    assert result["status"] == "cancelled" and "согласие" in result["status_label"]
    assert result["delivery"] == "unavailable" and not sent
