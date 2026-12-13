"""Ограничения частоты заявок (A-1).

Два разных ограничения с разными целями:
  • по IP — защита от скрипта, который шлёт заявки пачками. Не должно мешать классу,
    где 30 школьников выходят в интернет через один школьный Wi-Fi (один внешний IP);
  • по пробе — защита взрослого от спама: не больше N новых заявок на одну пробу в час,
    даже если заявки отменяют (отмена освобождает место, а сообщение взрослому уже ушло).
"""
import json
from pathlib import Path

from app.contacts import PROBE_REQUESTS_PER_HOUR
from app.main import IP_REQUESTS_PER_WINDOW
from test_api import client, make_client, sent  # noqa: F401 — фикстуры

SEED = Path(__file__).resolve().parent.parent / "data" / "probes.json"


def class_slots(n: int) -> list[str]:
    """n мест на тестовых пробах для 9 класса — каждое место занимает один школьник."""
    slots = []
    for p in json.loads(SEED.read_text(encoding="utf-8"))["probes"]:
        if p["min_grade"] <= 9 <= p["max_grade"]:
            slots += [p["id"]] * min(p["capacity"], PROBE_REQUESTS_PER_HOUR)
    assert len(slots) >= n, "в тестовых пробах не хватает мест для сценария"
    return slots[:n]


def request(client, probe_id: str, i: int, ip: str | None = None):
    headers = {"X-Forwarded-For": ip} if ip else {}
    return client.post("/api/contacts", json={"probe_id": probe_id, "nickname": f"ученик {i}", "grade": 9},
                       headers=headers)


def test_school_wifi_allows_a_class(client):
    """Целый класс с одного IP отправляет заявки — никто не получает «слишком много запросов»."""
    slots = class_slots(IP_REQUESTS_PER_WINDOW + 1)
    codes = [request(client, pid, i).status_code for i, pid in enumerate(slots[:-1])]
    assert codes == [201] * IP_REQUESTS_PER_WINDOW
    # Следующая заявка с того же IP в том же окне — уже похоже на скрипт.
    r = request(client, slots[-1], 99)
    assert r.status_code == 429 and r.json() == {"error": "too_many_requests"}


def test_probe_limit_stops_spam_to_adult(client, sent):
    """Заявка → отмена → заявка… Каждая заявка — сообщение взрослому. После лимита в час — стоп."""
    for i in range(PROBE_REQUESTS_PER_HOUR):
        r = request(client, "tech-talk-developer", i)
        assert r.status_code == 201, r.text
        client.post(f"/api/contacts/{r.json()['student_token']}/cancel")
    assert len(sent) == PROBE_REQUESTS_PER_HOUR  # по одному сообщению на заявку

    r = request(client, "tech-talk-developer", 99)
    assert r.status_code == 429 and r.json() == {"error": "probe_busy"}
    assert len(sent) == PROBE_REQUESTS_PER_HOUR  # взрослому больше ничего не ушло

    # Другие пробы этот лимит не затрагивает.
    assert request(client, "tech-site-bugs", 100).status_code == 201


def test_failed_attempts_do_not_use_probe_limit(client):
    """Ошибки школьника (ник с телефоном) не «съедают» лимит пробы — их взрослый не получает."""
    for _ in range(PROBE_REQUESTS_PER_HOUR + 2):
        r = client.post("/api/contacts", json={"probe_id": "tech-talk-developer",
                                               "nickname": "звони 87001234567", "grade": 9})
        assert r.status_code == 400
    assert request(client, "tech-talk-developer", 1).status_code == 201


def test_on_vercel_limit_is_per_student_ip(make_client):
    """На Vercel адрес посетителя приходит в X-Forwarded-For (Vercel его перезаписывает, подделать нельзя)."""
    client = make_client(trust_proxy_headers=True)
    slots = class_slots(IP_REQUESTS_PER_WINDOW + 1)
    for i, pid in enumerate(slots[:-1]):
        assert request(client, pid, i, ip="203.0.113.10").status_code == 201
    assert request(client, slots[-1], 98, ip="203.0.113.10").status_code == 429
    # Другая сеть (другой IP) не упирается в чужой лимит.
    assert request(client, slots[-1], 99, ip="198.51.100.7").status_code == 201


def test_header_ignored_outside_vercel(client):
    """Без Vercel заголовок мог прислать сам клиент — ему не верим, иначе лимит легко обойти."""
    slots = class_slots(IP_REQUESTS_PER_WINDOW + 1)
    for i, pid in enumerate(slots[:-1]):
        assert request(client, pid, i, ip=f"203.0.113.{i}").status_code == 201
    assert request(client, slots[-1], 99, ip="198.51.100.7").status_code == 429
