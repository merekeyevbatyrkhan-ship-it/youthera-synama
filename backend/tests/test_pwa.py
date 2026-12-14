"""Проверяем оболочку, переводы, версию и вес без сборки фронтенда."""
import gzip
import hashlib
import re
from pathlib import Path

FRONT = Path(__file__).resolve().parents[2] / "frontend"
JS = (FRONT / "app.js").read_text(encoding="utf-8")
SW = (FRONT / "sw.js").read_text(encoding="utf-8")


def test_bilingual_pwa():
    words = JS.split("var I18N = {", 1)[1].split("\n};", 1)[0]
    ru, kk = words.split("\n  kk: {")
    def keys(s):
        return sorted(re.findall(r'\b([a-z_0-9]+):\s*"', s))
    assert keys(ru) == keys(kk)
    assert len(keys(ru)) > 90
    assert set(re.findall(r'\btr\("([a-z_0-9]+)"\)', JS)) <= set(keys(ru))


def test_pwa_shell():
    names = re.findall(r'"([^"]+)"', SW.split("var SHELL = [")[1].split("];")[0])
    assert {"./", "index.html", "app.js", "styles.css", "tokens.css", "manifest.json", "icon.svg"} <= set(names)
    for name in names:
        assert name == "./" or (FRONT / name).is_file()
    files = sorted(f for f in FRONT.iterdir() if f.suffix and f.suffix != ".png")
    assert all(f.name in names for f in files if f.name != "sw.js")
    # Реальная передача идёт пофайлово. Учитываем все SVG и сам service worker.
    payloads = [f.read_bytes().replace(b"\r\n", b"\n") for f in files]
    assert sum(map(len, payloads)) < 100 * 1024
    assert sum(len(gzip.compress(x)) for x in payloads) < 32 * 1024
    shell = b"".join(p for f, p in zip(files, payloads) if f.name != "sw.js")
    icons = sorted(FRONT.glob("*.png"))
    assert all(f.name in names for f in icons)
    shell += b"".join(f.read_bytes() for f in icons)
    digest = hashlib.sha256(shell).hexdigest()[:10]
    assert f'VERSION = "synama-v7-{digest}"' in SW, f"Обновите версию оболочки в sw.js с хешем {digest}"


def test_offline_privacy_and_accessibility():
    index = (FRONT / "index.html").read_text(encoding="utf-8")
    assert "aria-live" not in index.split("<main", 1)[1].split(">", 1)[0]
    assert 'aria-live="polite"' in index
    assert "prefers-reduced-motion" in (FRONT / "styles.css").read_text(encoding="utf-8")
    assert '"/api/contacts/"' in SW and '"/api/probes"' in SW
    assert "synama.v1" in JS and "aria-describedby" in JS
