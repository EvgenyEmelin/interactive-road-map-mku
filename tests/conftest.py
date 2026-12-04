"""Общие фикстуры для юнит-тестов всех микросервисов."""

import os
import sys
from pathlib import Path

# Задаём тестовые переменные окружения ДО импорта модулей сервисов,
# чтобы Pydantic Settings мог создать экземпляры настроек.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db"
)
os.environ.setdefault("JWT_SECRET", "test-secret-key-32-chars-minimum")
os.environ.setdefault("JWT_ALGORITHM", "HS256")

# Добавляем корень проекта и директорию shared/ (где лежит пакет shared) в sys.path,
# чтобы импорты `from shared.db import ...` работали корректно.
_ROOT = Path(__file__).resolve().parents[1]
_SHARED_DIR = _ROOT / "shared"
for _p in (str(_ROOT), str(_SHARED_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from unittest.mock import AsyncMock, MagicMock  # noqa: E402

import pytest  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402


@pytest.fixture
def mock_session() -> AsyncSession:
    """Мок асинхронной сессии SQLAlchemy."""
    session = MagicMock(spec=AsyncSession)
    session.get = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.add = MagicMock()
    session.delete = AsyncMock()
    return session


@pytest.fixture
def mock_repo():
    """Базовый мок репозитория (можно наследовать в сервисных тестах)."""
    return MagicMock()


@pytest.fixture
def sample_user_id() -> str:
    """Пример UUID пользователя в виде строки."""
    import uuid

    return str(uuid.uuid4())


@pytest.fixture
def sample_road_id() -> str:
    """Пример UUID дороги в виде строки."""
    import uuid

    return str(uuid.uuid4())


@pytest.fixture
def sample_document_id() -> str:
    """Пример UUID документа в виде строки."""
    import uuid

    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Асинхронный итератор для мока get_session (используется в зависимостях FastAPI)
# ---------------------------------------------------------------------------


class _AsyncSessionContextManager:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return False


@pytest.fixture
def async_session_context(mock_session: AsyncSession) -> _AsyncSessionContextManager:
    """Контекстный менеджер, имитирующий async with get_session()."""
    return _AsyncSessionContextManager(mock_session)
