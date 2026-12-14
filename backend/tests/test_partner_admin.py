"""Анкета партнёра → модерация в админке → реальная проба → реальная метрика; Telegram-привязка."""
import re

from test_api import ADMIN, adult_token, client, make_client, sent  # noqa: F401 — фикстуры

PARTNER_FORM = {
    "name": "Айгерим", "contact": "команде: через учителя информатики",
    "ru_org": "Цветочная мастерская", "ru_adult_role": "флорист",
    "ru_title": "Свадебный букет к субботе", "ru_what_to_do": "Подобрать цветы под бюджет и собрать букет.",
    "ru_success": "Букет собран и посчитана себестоимость.", "interest": "hands", "format": "task",
    "duration_hours": "2", "min_grade": "8", "max_grade": "11", "capacity": "2", "district": "center",
    "consent": "1",
}


def login(client):
    r = client.post("/admin/login", data={"token": "secret"}, follow_redirects=False)
    assert r.status_code == 303 and "synama_admin" in r.headers["set-cookie"]


def test_partner_probe_goes_through_moderation(client, sent):
    assert "Стать наставником" in client.get("/partner").text
    assert "тәлімгері" in client.get("/partner?lang=kk").text

    r = client.post("/partner", data=PARTNER_FORM)
    assert r.status_code == 200 and "Спасибо" in r.text
    assert "https://t.me/synama_bot?start=" in r.text            # ссылка для привязки Telegram
    assert sent[-1][0] == "team" and "Новая анкета" in sent[-1][1]

    # Пока команда не проверила — школьники пробу не видят.
    probe_id = re.search(r"/admin/probes/(probe-[0-9a-f]+)", sent[-1][1]).group(1)
    ids = [i["id"] for i in client.get("/api/probes", params={"interest": "hands", "grade": 9, "limit": 10}).json()["items"]]
    assert probe_id not in ids
    assert client.get(f"/api/probes/{probe_id}").status_code == 404

    # Команда включает пробу → она реальная и стоит выше тестовых.
    login(client)
    assert "Свадебный букет" in client.get("/admin/probes").text
    client.post(f"/admin/probes/{probe_id}/action", data={"action": "activate"})
    items = client.get("/api/probes", params={"interest": "hands", "grade": 9}).json()["items"]
    assert items[0]["id"] == probe_id and items[0]["is_test"] is False
    assert items[0]["title"] == "Свадебный букет к субботе"
    assert items[0]["org"] == "Цветочная мастерская"

    # Реальная заявка → подтверждение взрослым → засчитывается в реальную метрику.
    client.post("/api/contacts", json={"probe_id": probe_id, "nickname": "Dana", "grade": 9, "lang": "kk"})
    at = adult_token(sent[-1][1])
    client.post(f"/a/{at}", data={"action": "confirm", "reply": "Суббота 12:00"})
    m = client.get("/api/admin/metrics", headers=ADMIN).json()
    assert m["real"]["confirmed"] == 1 and m["real"]["unique_adults_confirmed"] == 1
    assert "1 / 3" in client.get("/admin").text


def test_partner_form_validation(client):
    no_consent = {k: v for k, v in PARTNER_FORM.items() if k != "consent"}
    assert client.post("/partner", data=no_consent).status_code == 400
    r = client.post("/partner", data={**PARTNER_FORM, "ru_what_to_do": "Звоните 87011234567"})
    assert r.status_code == 400 and "телефоны" in r.text
    # Бот-ловушка: анкета не сохраняется.
    client.post("/partner", data={**PARTNER_FORM, "website": "spam"})
    login(client)
    assert client.get("/admin/probes").text.count("Свадебный букет") == 0


def test_admin_requires_login(client):
    for path in ("/admin", "/admin/probes", "/admin/adults", "/admin/contacts"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/admin/login"
    r = client.post("/admin/login", data={"token": "wrong"}, follow_redirects=False)
    assert r.headers["location"] == "/admin/login?error=1"
    login(client)
    for path in ("/admin", "/admin/probes", "/admin/probes/new", "/admin/adults", "/admin/contacts"):
        assert client.get(path).status_code == 200, path


def test_admin_creates_adult_and_probe(client):
    login(client)
    client.post("/admin/adults/save", data={"name": "Ерлан", "contact_note": "через школу", "lang": "kk", "consent": "1"})
    page = client.get("/admin/adults").text
    adult_id = re.search(r'name="id" value="(adult-[0-9a-f]+)"', page).group(1)
    assert "https://t.me/synama_bot?start=" in page
    r = client.post("/admin/probes/save", data={
        "adult_id": adult_id, "status": "active", "interest": "tech", "format": "talk", "duration_hours": "0.5",
        "min_grade": "8", "max_grade": "11", "capacity": "3", "district": "online", "skills": "web, data",
        "kk_title": "Бағдарламашымен әңгіме", "kk_what_to_do": "20 минут сұрақ қою.", "kk_success": "3 сұрақ қойылды.",
        "kk_adult_role": "бағдарламашы", "kk_org": "IT-компания"})
    assert r.status_code == 200 and "Пробы" in r.text
    items = client.get("/api/probes", params={"interest": "tech", "grade": 9, "lang": "ru"}).json()["items"]
    top = items[0]
    assert top["is_test"] is False and top["title"] == "Бағдарламашымен әңгіме"  # нет перевода → казахский текст


def test_admin_manual_status_needs_evidence(client):
    client.post("/api/contacts", json={"probe_id": "hands-bakery", "nickname": "Dana", "grade": 9})
    login(client)
    cid = client.get("/api/admin/contacts").json()["items"][0]["id"]  # cookie тоже даёт доступ к API
    r = client.post(f"/admin/contacts/{cid}/status", data={"status": "confirmed", "note": ""}, follow_redirects=False)
    assert "error" in r.headers["location"]
    client.post(f"/admin/contacts/{cid}/status", data={"status": "confirmed", "note": "звонок 13.12"})
    assert "звонок 13.12" in client.get("/admin/contacts").text


def test_telegram_link_via_webhook(client, sent):
    login(client)
    page = client.get("/admin/adults").text
    code = re.search(r"start=([\w-]+)", page).group(1)
    upd = {"update_id": 1, "message": {"text": f"/start {code}", "chat": {"id": 777}}}
    assert client.post("/api/telegram/webhook/wrong", json=upd).status_code == 403
    r = client.post("/api/telegram/webhook/hooksecret", json=upd,
                    headers={"X-Telegram-Bot-Api-Secret-Token": "hooksecret"})
    assert r.status_code == 200
    assert any(chat == "777" and ("Готово" in text or "Дайын" in text) for chat, text in sent)
    assert "✅ подключён" in client.get("/admin/adults").text

    # Команда узнаёт номер группового чата командой /id@бот.
    grp = {"update_id": 2, "message": {"text": "/id@synama_bot", "chat": {"id": -100123}}}
    client.post("/api/telegram/webhook/hooksecret", json=grp, headers={"X-Telegram-Bot-Api-Secret-Token": "hooksecret"})
    assert sent[-1] == ("-100123", "chat_id: -100123")
