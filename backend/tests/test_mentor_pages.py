"""Регрессии мобильных HTML-форм, приватности публичных страниц и печати."""
import re

import pytest

from app import adult_page, partner, public_pages
from test_api import adult_token, client, make_client, sent  # noqa: F401 — фикстуры
from test_partner_admin import PARTNER_FORM


def new_request(client, sent):
    result = client.post("/api/contacts", json={"probe_id": "tech-site-bugs", "nickname": "Aru", "grade": 9})
    assert result.status_code == 201
    return result.json()["student_token"], adult_token(sent[-1][1])


@pytest.mark.parametrize("lang", ["ru", "kk"])
def test_partner_guidance_and_field_errors(client, lang):
    """Все ошибки доступны по ссылке, поля и согласие сохраняются, наставник не создан."""
    cat = client.app.state.catalog
    before = len(cat.list_adults())
    body = {k.replace("ru_", f"{lang}_"): value for k, value in PARTNER_FORM.items()}
    body.update({f"{lang}_success": "", f"{lang}_title": '5 фото <образец>', "min_grade": "12"})
    result = client.post(f"/partner?lang={lang}", data=body)
    assert result.status_code == 400
    html = result.text
    assert f'<html lang="{lang}">' in html and "3–5" in html and "<details" in html
    assert "<script" not in html and "5 фото &lt;образец&gt;" in html
    for name in (f"{lang}_success", "max_grade"):
        assert f'href="#{name}"' in html and f'id="{name}-error"' in html
        assert re.search(fr'<[^>]*id="{name}"[^>]*aria-invalid="true"', html)
    assert re.search(r'<input[^>]+name="consent"[^>]+checked', html)
    assert len(cat.list_adults()) == before


def test_partner_consent_and_private_contact_are_field_specific(client, sent):
    result = client.post("/partner", data={**PARTNER_FORM, "consent": "", "ru_question": "ask@example.test"})
    assert result.status_code == 400 and 'id="consent-error"' in result.text
    assert 'id="ru_question-error"' in result.text and "ask@example.test" in result.text
    assert sent == []


def test_short_partner_form_and_telegram_next_step(client, sent):
    """Единственный закрытый контакт не публикуется даже на экране успешной отправки."""
    fields = {k: v for k, v in PARTNER_FORM.items() if k not in ("ru_adult_role", "capacity", "district", "interest")}
    result = client.post("/partner", data={**fields, "contact": "@mentor"})
    assert result.status_code == 200
    assert "Что дальше" in result.text and "Start" in result.text and "@mentor" not in result.text
    assert "https://t.me/synama_bot?start=" in result.text and 'rel="noreferrer' in result.text
    probe_id = re.search(r"/admin/probes/(probe-[0-9a-f]+)", sent[-1][1]).group(1)
    probe = client.app.state.catalog.get(probe_id)
    assert probe["status"] == "pending" and probe["capacity"] == 2 and probe["ru"]["adult_role"]


@pytest.mark.parametrize("lang", ["ru", "kk"])
def test_empty_reply_does_not_block_decline_and_reply_shown_after_confirmation(client, sent, lang):
    _, token = new_request(client, sent)
    path = f"/a/{token}?lang={lang}"
    html = client.get(path).text
    assert "<script" not in html and len(html.encode()) < 15_000
    assert "Aru" in html and "<time " in html and "UTC+5" in html
    assert re.search(r'<textarea[^>]+name="reply"[^>]+required', html)
    assert re.search(r'<button[^>]+value="decline"[^>]+formnovalidate', html)
    assert 'name="decline_reason"' in html and 'value="busy"' in html
    reply = 'Пятница 15:30, библиотека <фойе>'
    result = client.post(path, data={"action": "confirm", "reply": reply})
    assert "библиотека &lt;фойе&gt;" in result.text and 'name="adult_feedback"' in result.text
    assert len(result.content) < 15_000 and "<script" not in result.text


def test_rejected_text_is_correctable_without_markup_or_loss(client, sent):
    _, token = new_request(client, sent)
    service = client.app.state.service
    row = service.by_adult_token(token)
    probe = client.app.state.catalog.get(row["probe_id"])
    for state, field, key in (("requested", "reply", "reply"), ("confirmed", "adult_feedback", "feedback")):
        html = adult_page.render({**dict(row), "status": state}, probe, "kk",
                                 error=adult_page.privacy_message("kk"), **{key: "text <name>"})
        assert 'role="alert"' in html
        assert re.search(fr'<textarea[^>]+name="{field}"[^>]+aria-invalid="true"[^>]*>text &lt;name&gt;', html)


def test_poster_print_does_not_expose_meeting_or_script(client):
    html = client.get("/poster/hands-bakery").text
    assert "ОБРАЗЕЦ" in html and "ҮЛГІ" in html and "synama.test" in html
    assert "javascript:" not in html and "Тестовый взрослый" not in html
    assert "size:A4" in html and "viewBox=" in html
    probe = client.app.state.catalog.get("hands-bakery")
    assert all(probe[lang]["where"] not in html for lang in ("kk", "ru"))


def test_passport_uses_local_completion_date_not_last_edit(client, sent):
    student, adult = new_request(client, sent)
    client.post(f"/a/{adult}", data={"action": "confirm", "reply": "Суббота 11:00, фойе студии"})
    done = client.post(f"/a/{adult}", data={"action": "completed"})
    assert "noreferrer" in done.text and adult not in done.text
    assert len(done.content) < 15_000
    with client.app.state.catalog.db.connect() as db:
        db.execute("UPDATE contact_events SET at = ? WHERE status = 'completed'", ("2026-01-01T20:10:00+00:00",))
    client.post(f"/a/{adult}", data={"action": "repeat"})
    url = client.get(f"/api/contacts/{student}").json()["passport"]["url"]
    html = client.get(url.replace("https://synama.test", "")).text
    assert "02.01.2026" in html and "ТЕСТОВАЯ ЗАПИСЬ" in html
    assert "фойе студии" not in html and student not in html and adult not in html
    assert "viewBox=" in html and "size:A4" in html


def test_all_mentor_copy_has_both_languages():
    for module in (adult_page, partner, public_pages):
        assert set(module.T["ru"]) == set(module.T["kk"])
        assert all(module.T["kk"].values())


def test_invalid_limits_do_not_create_orphan_mentor(client, sent):
    before = len(client.app.state.catalog.list_adults())
    response = client.post("/partner", data={**PARTNER_FORM, "name": "A", "duration_hours": "nan",
                                             "district": "other", "capacity": "0", "min_grade": "13"})
    assert response.status_code == 400
    for field in ("name", "duration_hours", "district", "capacity", "min_grade"):
        assert f'id="{field}-error"' in response.text
    assert len(client.app.state.catalog.list_adults()) == before and not sent


def test_partner_optional_fields_persist_and_unlisted_skills_are_not_accepted(client, sent):
    fields = {**PARTNER_FORM, "ru_question": "Как научиться?", "interests_extra": ["tech", "people"],
              "ru_where": "Офис студии", "skills": "ask@example.test"}
    error = client.post("/partner", data={**fields, "consent": ""})
    assert '<details open' in error.text and 'value="tech" checked' in error.text
    assert 'value="Офис студии"' in error.text and 'value="Как научиться?"' in error.text
    assert client.post("/partner", data=fields).status_code == 200
    probe_id = re.search(r"/admin/probes/(probe-[0-9a-f]+)", sent[-1][1]).group(1)
    probe = client.app.state.catalog.get(probe_id)
    assert probe["interests"] == ["hands", "tech", "people"] and not probe["skills"]


def test_erased_contact_cannot_be_invited_again(client, sent):
    student, adult = new_request(client, sent)
    client.post(f"/a/{adult}", data={"action": "confirm", "reply": "Суббота 11:00, фойе студии"})
    client.post(f"/a/{adult}", data={"action": "completed"})
    client.delete(f"/api/contacts/{student}")
    html = client.get(f"/a/{adult}").text
    assert "Aru" not in html and "<form" not in html and "wa.me" not in html
