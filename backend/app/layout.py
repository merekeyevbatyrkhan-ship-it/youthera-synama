"""Лёгкая HTML-оболочка для страниц сервера. Общие с PWA цвета заданы в tokens.css."""
from datetime import datetime, timedelta, timezone
from html import escape

CSS = """
*{box-sizing:border-box}
body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:var(--bg);color:var(--ink);overflow-wrap:anywhere}
main{max-width:620px;margin:auto;padding:16px 16px 48px}
main.wide{max-width:1180px}
p,dl{margin:8px 0}h1,h2,h3{line-height:1.18;letter-spacing:-.02em;text-wrap:balance}
h1{font-size:clamp(24px,5vw,32px);margin:8px 0 12px}h2{font-size:20px;margin:24px 0 10px}
a,summary{color:var(--brand);text-underline-offset:3px}a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--brand);outline-offset:3px}
.top,.mark{display:flex;align-items:center;gap:10px}
.top{justify-content:space-between;flex-wrap:wrap;margin-bottom:16px}
.mark{font-size:20px;letter-spacing:-.04em;text-decoration:none;color:var(--ink);font-weight:800}
.mark small{font-size:13px;font-weight:500;color:var(--muted);letter-spacing:normal}
.switch{padding:10px 14px;border-radius:24px;border:1px solid var(--line);color:var(--ink);font-size:14px;font-weight:600;text-decoration:none;background:white}
.card,fieldset{min-width:0;border:1px solid var(--line);background:#fff;border-radius:var(--radius);padding:18px;margin:14px 0}
.card h2:first-child,.card p:first-child{margin-top:0}.card p:last-child{margin-bottom:0}
.small{font-size:14px}.muted,dt,.hint{color:var(--muted)}
dt,.hint{display:block;font-size:14px;font-weight:400}dd{margin:2px 0 10px}
.note,.ok,.err{border-radius:12px;padding:12px 14px;margin:12px 0;font-size:15px}
.note{background:#fff6d5;color:#684000}
.ok,.err{font-weight:600}.ok{background:#e1f6ee;color:var(--ok)}
.err,.btn.danger{background:#ffeaec;color:var(--danger)}
.err a{color:inherit}.field-error{color:var(--danger);font-size:14px;font-weight:600;margin:5px 0}
label{display:block;font-weight:650;margin:14px 0 6px;font-size:15px}
input:not([type=checkbox]):not([type=radio]),select,textarea{width:100%;min-width:0;min-height:var(--tap);padding:10px 12px;font:inherit;font-size:16px;border:1px solid #aab8d0;border-radius:10px;background:#fff;color:var(--ink);scroll-margin-top:36px}
[aria-invalid=true]{border:2px solid var(--danger)!important}
textarea{min-height:90px;resize:vertical;display:block}
.check{display:flex;align-items:flex-start;gap:10px;font-weight:450;cursor:pointer}
.check input{flex:none;width:22px;height:22px;margin:2px 0;accent-color:var(--brand)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:12px}.row>*{min-width:0}
.btn{display:inline-block;min-height:var(--tap);text-align:center;font:inherit;font-weight:700;border:0;border-radius:12px;padding:12px 18px;background:var(--brand);color:#fff;cursor:pointer;text-decoration:none}
.btn:hover,.switch:hover{filter:brightness(.95)}
.btn.wide{width:100%;margin-top:16px;font-size:17px;padding:14px}
.btn.sec{background:var(--brand-soft);color:var(--brand)}
.btn.s{min-height:44px;font-size:14px;padding:11px 12px;border-radius:10px}
legend{font-weight:700;padding:0 6px}fieldset{padding-top:6px}
summary{cursor:pointer;min-height:44px;font-weight:650;padding:10px 0}
.hp{position:absolute;left:-5000px}
@media(max-width:380px){.card,fieldset{padding:14px}.mark small{display:none}}
@media print{body{background:white;color:black}main{padding:0;max-width:none}.switch,.noprint{display:none}}
"""

ADMIN_CSS = """
.top nav a{display:inline-block;margin-right:10px;font-weight:600;padding:10px 0}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;font-size:14px}
th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:var(--brand-soft);font-size:13px}
.tag{display:inline-block;border-radius:8px;padding:3px 9px;font-size:13px;font-weight:700;background:var(--bg);color:var(--muted)}
.tag.active,.tag.confirmed,.tag.completed,.tag.repeat_invited,.tag.real{background:#e1f6ee;color:var(--ok)}
.tag.pending,.tag.requested,.tag.test{background:#fff6d5;color:#684000}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.stat{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px}.stat b{display:block;font-size:28px}
.inline{display:inline}.actions form{display:inline-block;margin:2px}
@media(max-width:700px){.scroll{overflow-x:auto}table{min-width:640px}.row{grid-template-columns:1fr}}
"""


def esc(v) -> str:
    return escape("" if v is None else str(v))


def oral_time(iso: str) -> datetime:
    """В БД используется UTC, местное время Уральска — UTC+5."""
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone(timedelta(hours=5)))


def brand(lang: str, switch_url: str = "") -> str:
    city, to, label = ("Орал", "ru", "Русский") if lang == "kk" else ("Уральск", "kk", "Қазақша")
    switch = (f'<a class="switch" href="{esc(switch_url)}" lang="{to}" hreflang="{to}">{label}</a>'
              if switch_url else "")
    return (f'<header class="top"><a class="mark" href="/"><img src="/icon.svg" width="34" height="34" alt="">'
            f'Сынама <small>{city}</small></a>{switch}</header>')


def page(title: str, body: str, lang: str = "ru", wide: bool = False, noindex: bool = True, extra_css: str = "") -> str:
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">{robots}'
            f'<meta name="referrer" content="no-referrer"><title>{esc(title)} · Сынама</title>'
            f'<link rel="icon" href="/icon.svg"><link rel="stylesheet" href="/tokens.css">'
            f'<style>{CSS}{ADMIN_CSS if wide else ""}{extra_css}</style></head>'
            f'<body><main class="{"wide" if wide else ""}">{body}</main></body></html>')


def options(items, selected) -> str:
    """items: [(value, label)]"""
    sel = {str(s) for s in (selected if isinstance(selected, (list, tuple, set)) else [selected])}
    return "".join(f'<option value="{esc(v)}"{" selected" if str(v) in sel else ""}>{esc(lbl)}</option>'
                   for v, lbl in items)


def error_attrs(name: str, error: str = "") -> str:
    return f' aria-invalid="true" aria-describedby="{name}-error"' if error else ""


def error_hint(name: str, error: str = "") -> str:
    return f'<p class="field-error" id="{name}-error">{esc(error)}</p>' if error else ""


def field(name: str, label: str, value="", hint: str = "", textarea: bool = False,
          required: bool = False, maxlength: int = 300, kind: str = "text", error: str = "") -> str:
    attrs = (" required" if required else "") + error_attrs(name, error)
    h = f'<span class="hint">{esc(hint)}</span>' if hint else ""
    if textarea:
        ctl = f'<textarea id="{name}" name="{name}" maxlength="{maxlength}"{attrs}>{esc(value)}</textarea>'
    else:
        ctl = f'<input type="{kind}" id="{name}" name="{name}" value="{esc(value)}" maxlength="{maxlength}"{attrs}>'
    return f'<label for="{name}">{esc(label)}{h}</label>{ctl}{error_hint(name, error)}'
