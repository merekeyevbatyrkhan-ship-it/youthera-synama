"""Настройки берутся из переменных окружения, чтобы не хранить секреты в репозитории."""
import os
import tempfile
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
    # Верить заголовку X-Forwarded-For с адресом посетителя. Включается само на Vercel (переменная VERCEL):
    # Vercel перезаписывает этот заголовок, клиент не может его подделать. Вне Vercel заголовок мог
    # прислать сам клиент, поэтому там берём адрес соединения.
    trust_proxy_headers: bool = False
    preview: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        d = cls()
        env = os.getenv
        # Vercel монтирует исходники только для чтения. Предпросмотр отделён от рабочих данных.
        if env("VERCEL_ENV") == "preview":
            host = env("VERCEL_URL")
            return cls(preview=True, db_path=str(Path(tempfile.gettempdir()) / "synama-preview.db"),
                       public_base_url=f"https://{host}" if host else d.public_base_url,
                       trust_proxy_headers=True)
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
            trust_proxy_headers=bool(env("VERCEL")),
        )


def client_ip(request, settings: Settings) -> str:
    """Адрес посетителя для ограничения частоты. Нигде не сохраняется — только в памяти лимитера."""
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
