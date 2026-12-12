"""Точка входа для Vercel: FastAPI-приложение «Сынамы» из папки backend.

Vercel находит переменную `app` в этом файле и направляет в неё все запросы.
Настройки (DATABASE_URL, PUBLIC_BASE_URL, ADMIN_TOKEN, токен бота) берутся из переменных окружения проекта.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app.main import create_app  # noqa: E402

app = create_app()
