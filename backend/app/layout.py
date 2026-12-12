"""Общий шаблон серверных HTML-страниц (анкета партнёра, админка): без JS, лёгкие."""
from html import escape

CSS = """
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:#f5f3ef;color:#1d1d1b;line-height:1.45}
main{max-width:560px;margin:0 auto;padding:18px 16px 48px}
main.wide{max-width:1100px}
h1{font-size:24px;margin:6px 0 12px}h2{font-size:18px;margin:22px 0 10px}
a{color:#1f6f5c}
.top{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.top nav a{margin-right:12px;font-weight:600}
.card{background:#fff;border:1px solid #e4e0d8;border-radius:14px;padding:16px;margin:12px 0}
.muted{color:#66655f}.small{font-size:13px}
.note{background:#fbf0d6;color:#6b4e00;border-radius:10px;padding:10px 12px;margin:12px 0;font-size:14px}
.ok{background:#e4f4ea;color:#17603a;border-radius:10px;padding:10px 12px;margin:12px 0;font-weight:600}
.err{background:#fbe9e7;color:#b3261e;border-radius:10px;padding:10px 12px;margin:12px 0;font-weight:600}
label{display:block;font-weight:600;margin:12px 0 4px;font-size:15px}
label .hint{display:block;font-weight:400;color:#66655f;font-size:13px}
input[type=text],input[type=password],input[type=number],select,textarea{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:2px solid #e4e0d8;border-radius:10px;background:#fff}
textarea{min-height:70px;resize:vertical}
.check{display:flex;gap:10px;align-items:flex-start;font-weight:400}.check input{margin-top:4px;width:20px;height:20px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.btn{display:inline-block;font:inherit;font-weight:700;border:0;border-radius:12px;padding:12px 18px;background:#1f6f5c;color:#fff;cursor:pointer;text-decoration:none}
.btn.wide{width:100%;margin-top:18px;font-size:17px;padding:14px}
.btn.sec{background:#e9e6df;color:#1d1d1b}.btn.s{padding:6px 10px;font-size:13px;border-radius:8px}
.btn.danger{background:#fbe9e7;color:#b3261e}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;font-size:14px}
th,td{padding:8px 10px;border-bottom:1px solid #eeeae2;text-align:left;vertical-align:top}
th{background:#f0ede6;font-size:13px}
.tag{display:inline-block;border-radius:99px;padding:2px 9px;font-size:12px;font-weight:700;background:#eceae5;color:#555}
.tag.active,.tag.confirmed,.tag.completed,.tag.repeat_invited,.tag.real{background:#e4f4ea;color:#17603a}
.tag.pending,.tag.requested,.tag.test{background:#fbf0d6;color:#6b4e00}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.stat{background:#fff;border:1px solid #e4e0d8;border-radius:14px;padding:14px}.stat b{display:block;font-size:28px}
.inline{display:inline}.actions form{display:inline-block;margin:2px}
fieldset{border:1px solid #e4e0d8;border-radius:12px;padding:6px 14px 14px;margin:14px 0}legend{font-weight:700;padding:0 6px}
.hp{position:absolute;left:-5000px}
@media(max-width:700px){.scroll{overflow-x:auto}table{min-width:640px}}
"""


def esc(v) -> str:
    return escape("" if v is None else str(v))


def page(title: str, body: str, lang: str = "ru", wide: bool = False, noindex: bool = True) -> str:
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">{robots}'
            f'<link rel="icon" href="/icon.svg"><title>{esc(title)} · Сынама</title><style>{CSS}</style></head>'
            f'<body><main class="{"wide" if wide else ""}">{body}</main></body></html>')


def options(items, selected) -> str:
    """items: [(value, label)]"""
    sel = {str(s) for s in (selected if isinstance(selected, (list, tuple, set)) else [selected])}
    return "".join(f'<option value="{esc(v)}"{" selected" if str(v) in sel else ""}>{esc(lbl)}</option>'
                   for v, lbl in items)


def field(name: str, label: str, value="", hint: str = "", textarea: bool = False,
          required: bool = False, maxlength: int = 300, kind: str = "text") -> str:
    req = " required" if required else ""
    h = f'<span class="hint">{esc(hint)}</span>' if hint else ""
    if textarea:
        ctl = f'<textarea id="{name}" name="{name}" maxlength="{maxlength}"{req}>{esc(value)}</textarea>'
    else:
        ctl = f'<input type="{kind}" id="{name}" name="{name}" value="{esc(value)}" maxlength="{maxlength}"{req}>'
    return f'<label for="{name}">{esc(label)}{h}</label>{ctl}'
