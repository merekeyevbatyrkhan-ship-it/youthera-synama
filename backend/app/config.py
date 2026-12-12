"""Настройки берутся из переменных окружения, чтобы не хранить секреты в репозитории."""
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    db_path: str = str(BACKEND_DIR / "synama.db")  # файл SQLite или postgresql://... (Supabase)
    db_schema: str = "synama"         # схема в Postgres; для SQLite не используется
    seed_file: str = str(BACKEND_DIR / "data" / "probes.json")  # тестовые пробы для пустой базы
    frontend_dir: str = str(BACKEND_DIR.parent / "frontend")
    public_base_url: str = "http://localhost:8000"
    admin_token: str = ""             # пусто = админка выключена
    telegram_bot_token: str = ""      # пусто = уведомления взрослым вручную
    telegram_bot_username: str = ""   # имя бота без @, для ссылок t.me/<бот>?start=...
    telegram_team_chat_id: str = ""   # чат команды: ручная пересылка и новости
    telegram_webhook_secret: str = ""  # секрет в адресе вебхука
    retention_days: int = 90          # через сколько дней обезличиваем заявки
    seed_test_data: bool = True       # загружать тестовые пробы в пустую базу

    @classmethod
    def from_env(cls) -> "Settings":
        d = cls()
        env = os.getenv
        return cls(
            db_path=env("DATABASE_URL") or env("SYNAMA_DB", d.db_path),
            db_schema=env("SYNAMA_DB_SCHEMA", d.db_schema),
            seed_file=env("SYNAMA_SEED_FILE", d.seed_file),
            frontend_dir=env("SYNAMA_FRONTEND_DIR", d.frontend_dir),
            public_base_url=env("PUBLIC_BASE_URL", d.public_base_url).rstrip("/"),
            admin_token=env("ADMIN_TOKEN", ""),
            telegram_bot_token=env("TELEGRAM_BOT_TOKEN", ""),
            telegram_bot_username=env("TELEGRAM_BOT_USERNAME", "").lstrip("@"),
            telegram_team_chat_id=env("TELEGRAM_TEAM_CHAT_ID", ""),
            telegram_webhook_secret=env("TELEGRAM_WEBHOOK_SECRET", ""),
            retention_days=int(env("SYNAMA_RETENTION_DAYS", "90")),
            seed_test_data=env("SYNAMA_SEED_TEST_DATA", "1") != "0",
        )
