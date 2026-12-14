from app.matching import MatchQuery, match, next_query, score_probe


def probe(pid, interests=("hands",), hours=2.0, grades=(8, 11), cap=2, adult="a1",
          lang="ru", test=True, skills=(), confirmed=True, fmt="task"):
    return {"id": pid, "interests": list(interests), "format": fmt, "duration_hours": hours,
            "min_grade": grades[0], "max_grade": grades[1], "capacity": cap, "adult_id": adult,
            "adult_lang": lang, "is_test": test, "skills": list(skills), "adult_confirmed": confirmed}


def test_hard_filters():
    q = MatchQuery(interest="hands", grade=9, max_hours=3)
    assert score_probe(probe("x", confirmed=False), q, {}) is None       # взрослый не подтвердил
    assert score_probe(probe("x", grades=(10, 11)), q, {}) is None       # класс не подходит
    assert score_probe(probe("x", hours=5), q, {}) is None               # дольше, чем есть времени
    assert score_probe(probe("x", cap=1), q, {"x": 1}) is None           # мест нет
    assert score_probe(probe("x"), MatchQuery("hands", 9, exclude={"x"}), {}) is None
    assert score_probe(probe("x"), q, {}) is not None


def test_primary_interest_first_and_shorter_wins():
    items = [probe("long", hours=6), probe("short", hours=0.5), probe("other", interests=("tech",), hours=0.5)]
    res = match(items, MatchQuery("hands", 9), {})
    assert [r["probe"]["id"] for r in res] == ["short", "long", "other"]
    assert res[2]["match"] == "alternative"


def test_real_probe_beats_test_probe():
    items = [probe("test", hours=1), probe("real", hours=3, test=False)]
    res = match(items, MatchQuery("hands", 9), {})
    assert res[0]["probe"]["id"] == "real"
    assert "verified" in res[0]["reasons"]


def test_language_and_format_bonus():
    q = MatchQuery("hands", 9, lang="kk", format="talk")
    plain = score_probe(probe("a"), q, {})[0]
    kk_talk = score_probe(probe("b", lang="kk", fmt="talk"), q, {})[0]
    assert kk_talk > plain


def test_next_after_like_keeps_direction_changes_adult():
    tried = probe("t", interests=("tech",), adult="a1", skills=("web", "data"))
    catalog = [tried, probe("same_adult", interests=("tech",), adult="a1", skills=("web",)),
               probe("new_adult", interests=("tech",), adult="a2", skills=("web", "data")),
               probe("hands", interests=("hands",), adult="a3")]
    res = match(catalog, next_query(tried, liked=True, grade=9, lang="ru", exclude=set()), {})
    ids = [r["probe"]["id"] for r in res]
    assert "t" not in ids and ids[0] == "new_adult"


def test_next_after_dislike_changes_direction():
    tried = probe("t", interests=("tech",), adult="a1")
    catalog = [tried, probe("tech2", interests=("tech",), adult="a2"),
               probe("people", interests=("people",), adult="a3")]
    res = match(catalog, next_query(tried, liked=False, grade=9, lang="ru", exclude=set()), {})
    assert res[0]["probe"]["id"] == "people"
