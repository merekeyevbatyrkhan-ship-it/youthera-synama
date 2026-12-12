"""Публичные страницы без JS:

/v/{code}          — запись «Паспорта проб»: школа, колледж или родители сканируют QR
                     и видят, что проба действительно прошла и её подтвердил наставник.
/poster/{probe_id} — плакат A4 на двух языках для организации: «Здесь можно попробовать
                     профессию». QR ведёт школьника сразу к запросу на эту пробу.
"""
from functools import lru_cache
from html import escape

import segno
from fastapi.responses import HTMLResponse

from .contacts import ContactError
from .layout import page
from .probes import localize


@lru_cache(maxsize=256)
def qr_svg(url: str, scale: int = 5) -> str:
    """QR-код как встроенный SVG: работает офлайн и при печати, без внешних сервисов."""
    return segno.make(url, error="m").svg_inline(scale=scale, border=2, dark="#1d1d1b")


T = {
    "ru": {
        "title": "Паспорт проб", "valid": "Подлинная запись «Сынама»",
        "student": "Школьник(-ца)", "grade": "класс", "probe": "Проба", "mentor": "Наставник",
        "duration": "Длительность", "date": "Дата", "skills": "Навыки",
        "by_adult": "Наставник подтвердил встречу и отметил, что проба прошла.",
        "by_student": "Наставник подтвердил встречу, итог отметил школьник.",
        "feedback": "Отзыв наставника", "repeat": "Наставник пригласил снова",
        "test": "ТЕСТОВАЯ ЗАПИСЬ — проба создана для демонстрации продукта, это не реальная организация.",
        "note": "Запись не содержит личных данных: только ник и класс. Проверить её можно по этому QR-коду.",
        "switch": "Қазақша",
    },
    "kk": {
        "title": "Сынамалар паспорты", "valid": "«Сынама» шынайы жазбасы",
        "student": "Оқушы", "grade": "сынып", "probe": "Сынама", "mentor": "Тәлімгер",
        "duration": "Ұзақтығы", "date": "Күні", "skills": "Дағдылар",
        "by_adult": "Тәлімгер кездесуді растады және сынаманың өткенін белгіледі.",
        "by_student": "Тәлімгер кездесуді растады, нәтижені оқушы белгіледі.",
        "feedback": "Тәлімгердің пікірі", "repeat": "Тәлімгер тағы шақырды",
        "test": "СЫНАҚ ЖАЗБАСЫ — сынама өнімді көрсету үшін жасалған, бұл нақты ұйым емес.",
        "note": "Жазбада жеке деректер жоқ: тек лақап ат пен сынып. Оны осы QR-код арқылы тексеруге болады.",
        "switch": "Русский",
    },
}

PASSPORT_CSS = """
.pass{border:3px solid #1f6f5c;border-radius:18px;background:#fff;padding:18px}
.seal{display:inline-block;background:#e4f4ea;color:#17603a;font-weight:700;border-radius:99px;padding:6px 12px}
.qr{text-align:center;margin:14px 0 4px}.qr svg{max-width:220px;height:auto}
dl{margin:10px 0}dt{font-size:13px;color:#66655f;margin-top:10px}dd{margin:2px 0 0;font-size:16px}
.test{background:#fbe9e7;color:#b3261e;border-radius:10px;padding:10px;font-weight:700;font-size:14px}
"""


def register(app, catalog, service, settings):
    @app.get("/v/{code}", response_class=HTMLResponse)
    def passport_entry(code: str, lang: str = "ru"):
        lang = lang if lang in T else "ru"
        tx = T[lang]
        try:
            row = service.by_passport(code)
        except ContactError:
            return HTMLResponse(page(tx["title"], f'<h1>{escape(tx["title"])}</h1><p class="err">404</p>', lang),
                                status_code=404)
        probe = catalog.get(row["probe_id"])
        card = localize(probe, lang) if probe else {}
        url = service.passport_url(code)
        other = "kk" if lang == "ru" else "ru"
        skills = ", ".join(probe.get("skills", [])) if probe else ""
        feedback = (f'<dt>{escape(tx["feedback"])}</dt><dd>«{escape(row["adult_feedback"])}»</dd>'
                    if row["adult_feedback"] else "")
        body = f"""<style>{PASSPORT_CSS}</style>
<div class="top"><b>Сынама · {"Орал" if lang == "kk" else "Уральск"}</b><a href="?lang={other}">{escape(tx["switch"])}</a></div>
<h1>{escape(tx["title"])}</h1>
{f'<p class="test">{escape(tx["test"])}</p>' if row["is_test_probe"] else ''}
<div class="pass"><span class="seal">✓ {escape(tx["valid"])}</span>
<dl>
<dt>{escape(tx["student"])}</dt><dd>{escape(row["nickname"])}, {row["grade"]} {escape(tx["grade"])}</dd>
<dt>{escape(tx["probe"])}</dt><dd><b>{escape(card.get("title", row["probe_id"]))}</b></dd>
<dt>{escape(tx["mentor"])}</dt><dd>{escape(card.get("adult_role", ""))} · {escape(card.get("org", ""))}</dd>
<dt>{escape(tx["duration"])}</dt><dd>{escape(card.get("duration_label", ""))} · {escape(card.get("format_label", ""))}</dd>
{f'<dt>{escape(tx["skills"])}</dt><dd>{escape(skills)}</dd>' if skills else ''}
<dt>{escape(tx["date"])}</dt><dd>{escape(row["updated_at"][:10])}</dd>
{feedback}
</dl>
<p class="small">{escape(tx["by_adult"] if row["completed_by"] in ("adult", "admin") else tx["by_student"])}</p>
{f'<p><span class="tag active">★ {escape(tx["repeat"])}</span></p>' if row["status"] == "repeat_invited" else ''}
<div class="qr">{qr_svg(url)}</div>
<p class="small muted" style="text-align:center">{escape(url)}</p>
</div>
<p class="small muted">{escape(tx["note"])}</p>"""
        return page(tx["title"], body, lang)

    @app.get("/poster/{probe_id}", response_class=HTMLResponse)
    def poster(probe_id: str):
        probe = catalog.get(probe_id)
        if not probe or probe["status"] != "active":
            return HTMLResponse(page("Плакат", '<p class="err">Проба не найдена или ещё не включена.</p>'),
                                status_code=404)
        url = f"{settings.public_base_url}/#/request/{probe_id}/qr"
        ru, kk = localize(probe, "ru"), localize(probe, "kk")
        grades = f'{probe["min_grade"]}–{probe["max_grade"]}'
        test = ('<p class="ptest">ТЕСТОВЫЙ ПЛАКАТ · СЫНАҚ ПЛАКАТЫ — для демонстрации</p>'
                if probe["is_test"] else "")
        body = f"""<style>
@page{{size:A4;margin:12mm}}
.poster{{background:#fff;border:6px solid #1f6f5c;border-radius:22px;padding:22px;text-align:center}}
.brand{{font-weight:800;color:#1f6f5c;letter-spacing:.04em}}
.big{{font-size:30px;line-height:1.15;margin:10px 0 2px}}.big2{{font-size:22px;color:#444;margin:0 0 14px}}
.ptitle{{font-size:20px;font-weight:700;margin:12px 0 4px}}.pmeta{{color:#555;margin:2px 0}}
.qr svg{{width:62%;max-width:300px;height:auto}}
.steps{{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:10px;font-size:14px}}
.steps span{{background:#f0ede6;border-radius:99px;padding:6px 12px}}
.ptest{{background:#fbe9e7;color:#b3261e;font-weight:700;border-radius:10px;padding:8px}}
.noprint{{text-align:center;margin:14px 0}}
@media print{{.noprint{{display:none}} body{{background:#fff}} main{{padding:0}}}}
</style>
<div class="noprint"><a class="btn" href="javascript:window.print()">Печать / Басып шығару</a></div>
<div class="poster">{test}
<div class="brand">СЫНАМА · ОРАЛ / УРАЛЬСК</div>
<h1 class="big">Мұнда мамандықты байқап көруге болады</h1>
<p class="big2">Здесь можно попробовать профессию</p>
<div class="qr">{qr_svg(url, scale=6)}</div>
<p class="ptitle">{escape(kk["title"])}</p>
<p class="pmeta">{escape(ru["title"])}</p>
<p class="pmeta">{escape(kk["adult_role"])} · {escape(kk["org"])}</p>
<p class="pmeta">{escape(kk["duration_label"])} / {escape(ru["duration_label"])} · {grades} сынып / класс</p>
<div class="steps"><span>1 · QR-ды сканерле / Сканируй QR</span><span>2 · Лақап ат + сынып / Ник + класс</span><span>3 · Тәлімгер растайды / Наставник подтвердит</span></div>
<p class="small muted" style="margin-top:12px">Тіркелусіз · Без регистрации · {escape(settings.public_base_url.replace("https://", ""))}</p>
</div>"""
        return page("Плакат · " + ru["title"], body, "kk")
