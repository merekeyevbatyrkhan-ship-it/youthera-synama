"""Публичный паспорт пробы и двуязычный плакат. QR и разметка печати не требуют JS."""
from functools import lru_cache
from urllib.parse import urlsplit

import segno
from fastapi.responses import HTMLResponse

from .contacts import ContactError
from .layout import brand, esc, oral_time, page
from .probes import localize


@lru_cache(maxsize=256)
def qr_svg(url: str, scale: int = 5) -> str:
    """Четыре свободных модуля по краям. Размер для экрана и для печати задаёт CSS."""
    return segno.make(url, error="m").svg_inline(scale=scale, border=4, omitsize=True, dark="#000")


T = {
    "ru": {
        "title": "Паспорт проб", "valid": "Подлинная запись «Сынама»",
        "demo_valid": "Подлинная запись тестового сценария",
        "grade": "класс", "date": "Итог отмечен", "skills": "Навыки",
        "by_adult": "Наставник подтвердил прохождение пробы.",
        "by_student": "Наставник подтвердил встречу, итог отметил школьник.",
        "by_admin": "Прохождение пробы отметила команда «Сынамы».",
        "feedback": "Отзыв наставника", "repeat": "Наставник пригласил снова",
        "test": "ТЕСТОВАЯ ЗАПИСЬ · Образец для демонстрации",
        "note": "По QR-коду можно проверить запись. Её видят все, у кого есть ссылка.",
        "print": "Для печати на A4 выберите «Печать» в меню браузера.",
        "not_found": "Запись не найдена или была удалена.",
        "poster": "Плакат", "unavailable": "Эта проба сейчас недоступна.",
        "headline": "Здесь можно попробовать профессию", "sample": "ОБРАЗЕЦ · ТЕСТОВЫЙ ПЛАКАТ",
        "steps": "Сканируй QR-код, укажи ник и класс, отправь запрос наставнику.",
        "free": "Без регистрации",
    },
    "kk": {
        "title": "Сынамалар паспорты", "valid": "«Сынама» шынайы жазбасы",
        "demo_valid": "Көрсетілімнің шынайы жазбасы",
        "grade": "сынып", "date": "Нәтиже белгіленген күн", "skills": "Дағдылар",
        "by_adult": "Тәлімгер сынаманың өткенін растады.",
        "by_student": "Тәлімгер кездесуді растады, нәтижені оқушы белгіледі.",
        "by_admin": "Сынаманың өткенін «Сынама» тобы белгіледі.",
        "feedback": "Тәлімгердің пікірі", "repeat": "Тәлімгер тағы шақырды",
        "test": "СЫНАҚ ЖАЗБАСЫ · Көрсетуге арналған үлгі",
        "note": "Жазбаны QR-код арқылы тексеруге болады. Оны сілтемесі бар кез келген адам көреді.",
        "print": "A4 парағына басып шығару үшін браузер мәзірінен «Басып шығару» тармағын таңдаңыз.",
        "not_found": "Жазба табылмады немесе жойылды.",
        "poster": "Плакат", "unavailable": "Бұл сынама қазір қолжетімсіз.",
        "headline": "Мұнда мамандықты байқап көруге болады", "sample": "ҮЛГІ · СЫНАҚ ПЛАКАТЫ",
        "steps": "QR-кодты сканерле, лақап атың мен сыныбыңды көрсетіп, тәлімгерге сұраныс жібер.",
        "free": "Тіркелудің қажеті жоқ",
    },
}

PRINT_CSS = """
@page{size:A4;margin:12mm}
.sheet{padding:clamp(16px,4vw,28px);border:2px solid var(--brand);border-top-width:8px;border-radius:20px;background:white}
.sample{padding:10px;border:2px dashed currentColor;color:var(--danger);font-weight:800;font-size:16px;border-radius:8px;text-align:center;margin:0 0 14px}
.qr{display:block;text-align:center}.qr svg{display:block;width:100%;height:auto;margin:auto;background:white}
.noprint{font-size:14px;text-align:center;color:var(--muted);margin:14px 0}
@media print{
  .sheet{padding:7mm;break-inside:avoid}.sample{margin-bottom:3mm;padding:2mm}
  .top{margin-bottom:4mm}body{font-size:11pt;line-height:1.35}
  a{color:inherit;text-decoration:none}.mark{font-size:16pt}
}
"""

PASSPORT_CSS = PRINT_CSS + """
.record{font-size:15px;color:var(--brand);font-weight:750}
.org{font-size:20px;font-weight:650;line-height:1.3}
.stamp{padding:14px;border-radius:12px;background:var(--brand-soft);margin:18px 0}
.stamp.verified{background:#e4f6ee;color:var(--ok)}
.stamp strong{display:block;line-height:1.35;font-size:18px;margin-top:4px}
.stamp time{font-variant-numeric:tabular-nums;font-weight:700}
dd{font-weight:600}.quote{padding-left:12px;border-left:4px solid var(--accent)}
.verify{border-top:1px dashed var(--line);margin-top:20px;padding-top:12px;display:grid;grid-template-columns:34% auto;gap:14px;align-items:center}
.verify .qr svg{max-width:185px}
.verify>div{min-width:0}
@media screen and (max-width:440px){.verify{grid-template-columns:1fr;text-align:center;gap:0}}
@media print{
  .stamp{border:1px solid currentColor;margin:4mm 0}
  .verify{grid-template-columns:45mm auto}.verify .qr svg{width:45mm}
  .sheet h1{font-size:21pt}.org{font-size:15pt}
}
"""

POSTER_CSS = PRINT_CSS + """
.poster{text-align:center}
.poster .top{justify-content:center}
.poster h1{font-size:clamp(24px,5.5vw,34px);line-height:1.12}
.subtitle{font-size:clamp(19px,4vw,25px);line-height:1.15;font-weight:650;color:var(--brand)}
.profession{padding:14px 0;margin:16px 0 4px;border-top:1px solid var(--line);line-height:1.3}
.profession h2{font-size:21px;margin:0 0 4px}
.profession p{margin:4px 0}
.meta{display:inline-block;border-radius:8px;background:var(--accent);font-size:15px;font-weight:700;padding:6px 12px}
.qr svg{max-width:260px}
.site{font-size:20px;font-weight:750}
.steps{line-height:1.35;margin:14px auto 0;max-width:44ch}
@media print{
  .poster h1{font-size:24pt;margin:2mm 0}.subtitle{font-size:17pt}
  .profession{margin:3mm 0 0;padding:3mm 0}.profession h2{font-size:15pt}
  .meta{font-size:12pt}.qr svg{width:62mm}.site{font-size:15pt}
  .steps{max-width:100%;font-size:12pt}
}
"""


def result_date(catalog, row) -> str:
    # Повторное приглашение и правки отзыва меняют updated_at, но не дату завершения.
    with catalog.db.connect() as db:
        event = db.execute("SELECT at FROM contact_events WHERE contact_id = ? AND status = 'completed' "
                           "ORDER BY id LIMIT 1", (row["id"],)).fetchone()
    if not event:
        return "—"
    date = oral_time(event["at"]).date()
    return f'<time datetime="{date.isoformat()}">{date:%d.%m.%Y}</time>'


def passport_body(catalog, row, card: dict, skills: list[str], url: str, lang: str) -> str:
    tx = T[lang]
    demo = row["is_test_probe"] or row["is_demo"]
    actor = row["completed_by"] if row["completed_by"] in ("adult", "admin") else "student"
    stamp = "stamp verified" if actor == "adult" and not demo else "stamp"
    sample = f'<p class="sample">{esc(tx["test"])}</p>' if demo else ""
    details = ""
    if skills:
        details += f'<dt>{esc(tx["skills"])}</dt><dd>{esc(", ".join(skills))}</dd>'
    if row["adult_feedback"]:
        details += f'<dt>{esc(tx["feedback"])}</dt><dd class="quote">«{esc(row["adult_feedback"])}»</dd>'
    repeat = f'<p><strong>{esc(tx["repeat"])}</strong></p>' if row["status"] == "repeat_invited" else ""
    other = "kk" if lang == "ru" else "ru"
    grade = f'{row["grade"]}{"-" if lang == "kk" else " "}{tx["grade"]}'
    return f"""{brand(lang, f"?lang={other}")}
<article class="sheet">{sample}
<div class="record">{esc(tx["title"])}</div>
<h1>{esc(card["title"])}</h1>
<p class="org">{esc(card["org"])}</p>
<p>{esc(card["adult_role"])} · {esc(card["format_label"])} · {esc(card["duration_label"])}</p>
<p class="muted small">{esc(row["nickname"])}, {esc(grade)}</p>
<div class="{stamp}">{esc(tx["date"])} · {result_date(catalog, row)}
<strong>{esc(tx["by_" + actor])}</strong>{repeat}</div>
{f'<dl>{details}</dl>' if details else ''}
<footer class="verify"><div class="qr" aria-hidden="true">{qr_svg(url)}</div>
<div><strong>{esc(tx["demo_valid" if demo else "valid"])}</strong>
<p class="small muted">{esc(tx["note"])}</p><a class="small" href="{esc(url)}">{esc(url)}</a></div></footer>
</article><p class="noprint">{esc(tx["print"])}</p>"""


def poster_body(probe: dict, url: str) -> str:
    kk, ru = T["kk"], T["ru"]
    k = localize(probe, "kk", include_where=False)
    r = localize(probe, "ru", include_where=False)
    grades = f'{probe["min_grade"]}–{probe["max_grade"]}'
    site = urlsplit(url).netloc
    sample = (f'<div class="sample">{esc(kk["sample"])}<br><span lang="ru">{esc(ru["sample"])}</span></div>'
              if probe["is_test"] else "")
    # Если перевод ещё не готов, не дублируем одну и ту же строку на двух языках.
    subtitle = f'<p lang="ru"><b>{esc(r["title"])}</b></p>' if k["title"] != r["title"] else ""
    org = esc(k["org"])
    if k["org"] != r["org"]:
        org += f' / <span lang="ru">{esc(r["org"])}</span>'
    return f"""<article class="sheet poster">{brand("kk")}{sample}
<h1>{esc(kk["headline"])}</h1>
<p class="subtitle" lang="ru">{esc(ru["headline"])}</p>
<section class="profession"><h2 lang="{k["fallback_lang"] or "kk"}">{esc(k["title"])}</h2>{subtitle}
<p class="muted">{org}</p></section>
<div class="meta">{esc(k["duration_label"])} / <span lang="ru">{esc(r["duration_label"])}</span>
 · {grades} сынып / <span lang="ru">класс</span></div>
<a class="qr" href="{esc(url)}"><span aria-hidden="true">{qr_svg(url, scale=6)}</span>
<span class="site">{esc(site)}</span></a>
<p class="small muted">{esc(kk["free"])} · <span lang="ru">{esc(ru["free"])}</span></p>
<div class="steps"><b>{esc(kk["steps"])}</b><p lang="ru">{esc(ru["steps"])}</p></div>
</article><p class="noprint">{esc(kk["print"])}<br><span lang="ru">{esc(ru["print"])}</span></p>"""


def register(app, catalog, service, settings):
    @app.get("/v/{code}", response_class=HTMLResponse)
    def passport_entry(code: str, lang: str = "ru"):
        lang = lang if lang in T else "ru"
        tx = T[lang]
        try:
            row = service.by_passport(code)
        except ContactError:
            row = None
        probe = catalog.get(row["probe_id"]) if row else None
        if not probe:
            other = "kk" if lang == "ru" else "ru"
            body = brand(lang, f"?lang={other}") + f'<h1>{esc(tx["title"])}</h1><p class="err">{esc(tx["not_found"])}</p>'
            return HTMLResponse(page(tx["title"], body, lang), status_code=404)
        card = localize(probe, lang, include_where=False)
        body = passport_body(catalog, row, card, probe["skills"], service.passport_url(code), lang)
        return page(tx["title"], body, lang, extra_css=PASSPORT_CSS)

    @app.get("/poster/{probe_id}", response_class=HTMLResponse)
    def poster(probe_id: str):
        probe = catalog.get(probe_id)
        if not probe or not probe["adult_confirmed"]:
            body = (brand("kk") + f'<p class="err">{esc(T["kk"]["unavailable"])}<br>'
                    f'<span lang="ru">{esc(T["ru"]["unavailable"])}</span></p>')
            return HTMLResponse(page(T["kk"]["poster"], body, "kk"), status_code=404)
        url = f"{settings.public_base_url}/#/request/{probe_id}/qr"
        return page(T["kk"]["poster"], poster_body(probe, url), "kk", extra_css=POSTER_CSS)
