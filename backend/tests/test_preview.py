"""Vercel Preview должен работать без доступа к боевой базе и каналу уведомлений."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import BACKEND_DIR, Settings
from app.main import create_app


def test_vercel_preview_is_isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.setenv("VERCEL_URL", "demo.example.vercel.app")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test")
    monkeypatch.setenv("DATABASE_URL", "postgresql://example.invalid/test")
    monkeypatch.setenv("SYNAMA_SEED_TEST_DATA", "0")
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    s = Settings.from_env()
    assert Path(s.db_path).parent == tmp_path and not s.telegram_bot_token
    assert s.public_base_url == "https://demo.example.vercel.app"
    client = TestClient(create_app(s))
    assert client.get("/api/health").json()["probes"] == 12
    assert client.get("/api/meta").json()["preview"]
    html = client.get("/partner").text
    assert "Предпросмотр" in html and 'type="submit" disabled' in html
    assert "Алдын ала" in client.get("/partner?lang=kk").text
    assert client.post("/partner", data={}).status_code == 403
    assert client.get("/").status_code == 200
    assert client.get("/sw.js").status_code == 200


def test_production_does_not_use_preview_database(monkeypatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql://example.invalid/test")
    assert Settings.from_env().db_path == "postgresql://example.invalid/test"
    monkeypatch.delenv("DATABASE_URL")
    monkeypatch.delenv("SYNAMA_DB", raising=False)
    assert Settings.from_env().db_path == str(BACKEND_DIR / "synama.db")
