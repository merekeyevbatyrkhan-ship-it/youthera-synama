"""Собственная логика подбора проб.

Шаг 1 — жёсткие фильтры: проба выключена, взрослый не подтвердил, класс не подходит,
          проба длиннее, чем есть времени, места закончились, уже пробовал.
Шаг 2 — баллы: интерес, длительность, формат, язык взрослого, реальность пробы,
          свободные места, похожие навыки (после удачной пробы), новый взрослый.
Шаг 3 — сортировка и объяснение «почему тебе это» (reasons).

Функции чистые (без БД), поэтому их легко тестировать и объяснить жюри.
"""
from dataclasses import dataclass, field

# Веса — в одном месте, чтобы было видно, что важнее.
W_INTEREST_PRIMARY = 50
W_INTEREST_SECONDARY = 25
W_SHORT_MAX = 20          # чем короче проба, тем больше (до 20)
W_FORMAT = 15
W_LANG = 10
W_REAL = 25               # реальная проба важнее тестовой
W_FREE_SLOTS_MAX = 10
W_SKILL = 8               # за каждый общий навык, максимум 3
W_SAME_ADULT = -30
W_AVOID_INTEREST = -40


@dataclass
class MatchQuery:
    interest: str | None          # hands | tech | people | None (любой)
    grade: int
    lang: str = "ru"
    max_hours: float | None = None
    format: str | None = None
    exclude: set[str] = field(default_factory=set)
    prefer_skills: set[str] = field(default_factory=set)
    avoid_adult: str | None = None
    avoid_interest: str | None = None


def score_probe(p: dict, q: MatchQuery, load: dict[str, int]) -> tuple[float, list[str]] | None:
    """Возвращает (баллы, причины) или None, если проба не проходит фильтры."""
    if not p.get("adult_confirmed") or p.get("active") is False:
        return None
    if p["id"] in q.exclude:
        return None
    if not (p["min_grade"] <= q.grade <= p["max_grade"]):
        return None
    if q.max_hours is not None and p["duration_hours"] > q.max_hours:
        return None
    free = p["capacity"] - load.get(p["id"], 0)
    if free <= 0:
        return None

    score, reasons = 0.0, []
    interests = p["interests"]
    if q.interest and interests[0] == q.interest:
        score += W_INTEREST_PRIMARY
        reasons.append("interest_primary")
    elif q.interest and q.interest in interests:
        score += W_INTEREST_SECONDARY
        reasons.append("interest_secondary")

    if q.avoid_interest and interests[0] == q.avoid_interest:
        score += W_AVOID_INTEREST
    elif q.avoid_interest:
        reasons.append("new_direction")

    short_bonus = W_SHORT_MAX * (1 - min(p["duration_hours"], 8) / 8)
    score += short_bonus
    if p["duration_hours"] <= 1:
        reasons.append("short")

    if q.format and p["format"] == q.format:
        score += W_FORMAT
        reasons.append("format")

    if p["adult_lang"] == q.lang:
        score += W_LANG
        reasons.append("lang")

    if not p["is_test"]:
        score += W_REAL
        reasons.append("verified")

    score += W_FREE_SLOTS_MAX * free / p["capacity"]

    common = q.prefer_skills & set(p.get("skills", []))
    if common:
        score += W_SKILL * min(len(common), 3)
        reasons.append("skills")

    if q.avoid_adult:
        if p["adult_id"] == q.avoid_adult:
            score += W_SAME_ADULT
        else:
            reasons.append("new_adult")

    return round(score, 2), reasons


def match(probes: list[dict], q: MatchQuery, load: dict[str, int], limit: int = 3) -> list[dict]:
    """Топ-N проб. match='primary' — по интересу, 'alternative' — запасной вариант."""
    scored = []
    for p in probes:
        res = score_probe(p, q, load)
        if res is None:
            continue
        s, reasons = res
        is_primary = q.interest is None or q.interest in p["interests"]
        scored.append({"probe": p, "score": s, "reasons": reasons,
                       "match": "primary" if is_primary else "alternative"})
    # Сначала совпадающие по интересу; внутри — реальные пробы раньше тестовых, потом по баллам,
    # при равенстве — короче, потом id. Так реальная проба не вытесняется тремя тестовыми.
    scored.sort(key=lambda r: (r["match"] != "primary", r["probe"]["is_test"], -r["score"],
                               r["probe"]["duration_hours"], r["probe"]["id"]))
    # Внутри одного уровня соответствия и достоверности сначала показываем разных наставников.
    seen = set()
    for item in scored:
        key = (item["match"], item["probe"]["is_test"], item["probe"]["adult_id"])
        item["repeated"] = key in seen
        seen.add(key)
    scored.sort(key=lambda r: (r["match"] != "primary", r["probe"]["is_test"], r["repeated"]))
    return scored[:limit]


def next_query(tried: dict, liked: bool, grade: int, lang: str, exclude: set[str]) -> MatchQuery:
    """Что предложить после пробы.

    Понравилось → то же направление, похожие навыки, но другой взрослый.
    Не понравилось → другое направление, чтобы проверить себя иначе.
    """
    exclude = set(exclude) | {tried["id"]}
    if liked:
        return MatchQuery(interest=tried["interests"][0], grade=grade, lang=lang, exclude=exclude,
                          prefer_skills=set(tried.get("skills", [])), avoid_adult=tried["adult_id"])
    return MatchQuery(interest=None, grade=grade, lang=lang, exclude=exclude,
                      avoid_interest=tried["interests"][0], avoid_adult=tried["adult_id"])
