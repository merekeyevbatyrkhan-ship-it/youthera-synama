"""Одноразовая привязка наставника. Вместо Telegram используется fake_sender."""
from app.bot import handle_update
from test_api import client, make_client, sent  # noqa: F401 — фикстуры


def start(client, code, chat, kind="private"):
    update = {"message": {"text": f"/start {code}", "chat": {"id": chat, "type": kind}}}
    state = client.app.state
    return handle_update(update, state.catalog, state.service.notifier)


def test_telegram_link_code_is_single_use(client, sent):
    cat = client.app.state.catalog
    aid = cat.create_adult("Тест", "ru", consent=True)
    old = cat.get_adult(aid)["link_code"]
    assert "Готово" in start(client, old, 111)
    new = cat.get_adult(aid)["link_code"]
    assert new != old
    sent.clear()
    assert "Здравствуйте" in start(client, old, 222)
    assert "уже подключены" in start(client, new, 111)
    assert not any(chat == "team" for chat, _ in sent)
    assert "уже использован" in start(client, new, 222)
    warnings = [msg for chat, msg in sent if chat == "team"]
    assert len(warnings) == 1 and aid in warnings[0] and new not in warnings[0]
    assert cat.get_adult(aid)["telegram_chat_id"] == "111"
    assert cat.get_adult(aid)["link_code"] == new


def test_binding_requires_private_chat_and_unlink_invalidates_code(client, sent):
    cat = client.app.state.catalog
    aid = cat.create_adult("Тест", "kk", consent=True)
    code = cat.get_adult(aid)["link_code"]
    start(client, code, -123, "group")
    assert cat.get_adult(aid)["telegram_chat_id"] is None
    assert "Дайын" in start(client, code, 111)
    code = cat.get_adult(aid)["link_code"]
    assert "қосыл" in start(client, code, 111)
    cat.update_adult(aid, "Тест", "kk", None, None, True)
    fresh = cat.get_adult(aid)["link_code"]
    assert fresh != code
    start(client, code, 222)
    assert cat.get_adult(aid)["telegram_chat_id"] is None
    assert "Дайын" in start(client, fresh, 333)


def test_consent_withdrawal_invalidates_old_invitations(client):
    catalog = client.app.state.catalog
    aid = catalog.create_adult("Тест", consent=True)
    old = catalog.get_adult(aid)["link_code"]
    catalog.update_adult(aid, "Тест", "ru", None, None, False)
    assert "Здравствуйте" in start(client, old, 111)
    catalog.update_adult(aid, "Тест", "ru", None, None, True)
    assert "Здравствуйте" in start(client, old, 222)
    fresh = catalog.get_adult(aid)["link_code"]
    assert fresh != old and "Готово" in start(client, fresh, 333)
