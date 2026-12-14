"""Разбор HTML-форм (без python-multipart) и сборка пробы из полей формы."""
from urllib.parse import parse_qs

from .i18n import duration_label, t
from .probes import DISTRICTS, FORMATS, INTERESTS, TEXT_FIELDS

DURATIONS = (0.5, 1, 2, 3, 4, 5, 8, 12, 20)


class Form:
    def __init__(self, body: bytes):
        self.data = parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True)

    def get(self, name: str, default: str = "", maxlen: int = 1000) -> str:
        return (self.data.get(name) or [default])[0].strip()[:maxlen]

    def getlist(self, name: str) -> list[str]:
        return [v.strip() for v in self.data.get(name, []) if v.strip()]

    def int(self, name: str, default: int) -> int:
        try:
            return int(self.get(name, str(default)))
        except ValueError:
            return default

    def float(self, name: str, default: float) -> float:
        try:
            return float(self.get(name, str(default)).replace(",", "."))
        except ValueError:
            return default

    def flag(self, name: str) -> bool:
        return self.get(name) in ("1", "on", "true", "yes")

    def as_dict(self) -> dict:
        return {k: (v[0] if len(v) == 1 else v) for k, v in self.data.items()}


def probe_from_form(f: Form, langs=("ru", "kk")) -> dict:
    """Поля формы → словарь пробы. Главный интерес идёт первым в списке interests."""
    primary = f.get("interest")
    extra = [i for i in f.getlist("interests_extra") if i in INTERESTS and i != primary]
    p = {
        "interests": ([primary] if primary in INTERESTS else []) + extra,
        "format": f.get("format"),
        "duration_hours": f.float("duration_hours", 0),
        "min_grade": f.int("min_grade", 8),
        "max_grade": f.int("max_grade", 11),
        "capacity": f.int("capacity", 1),
        "district": f.get("district"),
        "skills": [s.strip().lower() for s in f.get("skills").split(",") if s.strip()][:8],
    }
    for lang in langs:
        texts = {fld: f.get(f"{lang}_{fld}", maxlen=400) for fld in TEXT_FIELDS}
        if any(texts.values()):
            p[lang] = texts
    return p


def choice_lists(lang: str) -> dict:
    return {
        "interests": [(i, t(lang, f"interest.{i}")) for i in INTERESTS],
        "formats": [(x, t(lang, f"format.{x}")) for x in FORMATS],
        "districts": [(d, t(lang, f"district.{d}")) for d in DISTRICTS],
        "durations": [(str(d), duration_label(d, lang)) for d in DURATIONS],
        "grades": [(str(g), str(g)) for g in range(7, 13)],
    }
