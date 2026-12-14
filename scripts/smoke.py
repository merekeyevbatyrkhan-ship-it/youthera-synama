"""Проверка открытого стенда. Только GET, без авторизации и создания заявок."""
import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

CHECKS = {
    "/api/health": lambda body: json.loads(body)["ok"] is True,
    "/api/meta?lang=ru": lambda body: bool(json.loads(body)["interests"]),
    "/api/meta?lang=kk": lambda body: bool(json.loads(body)["interests"]),
    "/api/probes?grade=9&interest=hands": lambda body: bool(json.loads(body)["items"]),
    "/": lambda body: 'src="app.js"' in body,
    "/partner": lambda body: 'action="/partner?lang=ru"' in body,
    "/partner?lang=kk": lambda body: 'action="/partner?lang=kk"' in body,
    "/admin/login": lambda body: "<html" in body,
    "/sw.js": lambda body: "synama-v7-" in body,
}


class NoRedirect(HTTPRedirectHandler):
    """Редирект на страницу входа хостинга не означает, что сайт работает."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def smoke(base):
    opener = build_opener(NoRedirect)
    passed = 0
    for route, check in CHECKS.items():
        try:
            request = Request(base + route, headers={"User-Agent": "Synama-Smoke/1.0"})
            with opener.open(request, timeout=20) as response:
                ok = response.status == 200 and check(response.read().decode("utf-8"))
            print("OK" if ok else "INVALID", route)
            passed += int(ok)
        except HTTPError as exc:
            print("HTTP", exc.code, route)
        except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
            print(type(exc).__name__, route)
    print(f"{passed}/{len(CHECKS)}")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Корневой адрес, например http://127.0.0.1:8000")
    args = parser.parse_args()
    url = urlsplit(args.url)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username or url.password
            or url.query or url.fragment or url.path not in ("", "/")):
        parser.error("Нужен корневой адрес без логина, пароля и параметров.")
    sys.exit(smoke(args.url.rstrip("/")))
