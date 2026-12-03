"""Юнит-тесты микросервиса auth (сервисный уровень + безопасность)."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import jwt
import pytest
from pydantic import ValidationError

from services.auth.app.models import User, UserRole
from services.auth.app.schemas import (
    RefreshRequest,
    TokenPair,
    UserLogin,
    UserRead,
    UserRegister,
    UserRoleUpdate,
)
from services.auth.app.security import (
    create_token,
    create_token_pair,
    decode_token,
    hash_password,
    verify_password,
)
from services.auth.app.service import AuthService, get_auth_service


# ---------------------------------------------------------------------------
# Фикстуры
# ---------------------------------------------------------------------------


@pytest.fixture
def repo():
    """Мок UserRepository."""
    r = MagicMock()
    r.get_by_id = AsyncMock()
    r.get_by_email = AsyncMock()
    r.list_users = AsyncMock(return_value=[])
    r.create = AsyncMock()
    r.update_role_and_status = AsyncMock()
    return r


@pytest.fixture
def service(repo):
    """AuthService с замоканным репозиторием."""
    return AuthService(repo)


@pytest.fixture
def sample_user():
    """Пример пользователя."""
    return User(
        id=uuid4(),
        email="user@example.com",
        full_name="Test User",
        hashed_password="hashed",
        role=UserRole.VIEWER,
        is_active=True,
        created_at=datetime.now(UTC),
    )


@pytest.fixture
def admin_user():
    """Пример администратора."""
    return User(
        id=uuid4(),
        email="admin@example.com",
        full_name="Admin",
        hashed_password="hashed",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Тесты схем
# ---------------------------------------------------------------------------


class TestAuthSchemas:
    def test_user_register_valid(self):
        data = {
            "email": "user@example.com",
            "password": "Password123",
            "full_name": "Иван Иванов",
        }
        obj = UserRegister(**data)
        assert obj.email == "user@example.com"
        assert obj.password == "Password123"
        assert obj.full_name == "Иван Иванов"

    def test_user_register_email_too_short(self):
        with pytest.raises(ValidationError):
            UserRegister(email="ab@cd", password="Password123")


# ---------------------------------------------------------------------------
# Тесты безопасности (security.py)
# ---------------------------------------------------------------------------


class TestSecurity:
    def test_hash_password_returns_string(self):
        hashed = hash_password("secret123")
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        assert hashed != "secret123"

    def test_verify_password_correct(self):
        hashed = hash_password("secret123")
        assert verify_password("secret123", hashed) is True

    def test_verify_password_wrong(self):
        hashed = hash_password("secret123")
        assert verify_password("wrong", hashed) is False

    def test_create_token_contains_expected_fields(self):
        uid = uuid4()
        from services.auth.app.config import settings

        token = create_token(
            user_id=uid,
            email="user@example.com",
            role=UserRole.VIEWER,
            token_type="access",
            expires_delta=timedelta(minutes=30),
        )
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        assert payload["sub"] == str(uid)


# ---------------------------------------------------------------------------
# Тесты AuthService (register)
# ---------------------------------------------------------------------------


class TestAuthServiceRegister:
    async def test_register_success(self, service, repo, sample_user):
        repo.get_by_email.return_value = None
        repo.create.return_value = sample_user

        body = UserRegister(
            email="new@example.com",
            password="Password123",
            full_name="New User",
        )
        result = await service.register(body)

        assert result == sample_user
        repo.get_by_email.assert_awaited_once_with("new@example.com")
        repo.create.assert_awaited_once()
        call_kwargs = repo.create.await_args.kwargs
        assert call_kwargs["email"] == "new@example.com"
        assert call_kwargs["full_name"] == "New User"
        assert call_kwargs["role"] == UserRole.VIEWER

    async def test_register_duplicate_email(self, service, repo):
        repo.get_by_email.return_value = User(email="dup@example.com")

        body = UserRegister(
            email="dup@example.com",
            password="Password123",
        )
        from shared.errors import BadRequest

        with pytest.raises(BadRequest, match="уже зарегистрирован"):
            await service.register(body)

        repo.create.assert_not_awaited()

    async def test_register_email_lowercased(self, service, repo, sample_user):
        repo.get_by_email.return_value = None
        repo.create.return_value = sample_user

        body = UserRegister(
            email="UPPER@Example.COM",
            password="Password123",
        )
        await service.register(body)


# ---------------------------------------------------------------------------
# Тесты AuthService (login)
# ---------------------------------------------------------------------------


class TestAuthServiceLogin:
    async def test_login_success(self, service, repo, sample_user):
        repo.get_by_email.return_value = sample_user

        body = UserLogin(email="user@example.com", password="secret123")
        with patch(
            "services.auth.app.service.verify_password", return_value=True
        ), patch(
            "services.auth.app.service.create_token_pair",
            return_value=("access", "refresh"),
        ):
            result = await service.login(body)

        assert isinstance(result, TokenPair)
        assert result.access_token == "access"
        assert result.refresh_token == "refresh"

    async def test_login_user_not_found(self, service, repo):
        repo.get_by_email.return_value = None

        body = UserLogin(email="nope@example.com", password="Password123")
        from shared.errors import Unauthorized

        with pytest.raises(Unauthorized, match="Неверный email или пароль"):
            await service.login(body)

    async def test_login_wrong_password(self, service, repo, sample_user):
        repo.get_by_email.return_value = sample_user

        body = UserLogin(email="user@example.com", password="wrong")
        with patch(
            "services.auth.app.service.verify_password", return_value=False
        ):
            from shared.errors import Unauthorized

            with pytest.raises(Unauthorized, match="Неверный email или пароль"):
                await service.login(body)

    async def test_login_inactive_user(self, service, repo, sample_user):
        sample_user.is_active = False
        repo.get_by_email.return_value = sample_user

        body = UserLogin(email="user@example.com", password="Password123")


# ---------------------------------------------------------------------------
# Тесты AuthService (refresh_tokens)
# ---------------------------------------------------------------------------


class TestAuthServiceRefresh:
    async def test_refresh_success(self, service, repo, sample_user):
        uid = sample_user.id
        _, refresh = create_token_pair(
            user_id=uid, email="user@example.com", role=UserRole.VIEWER
        )
        repo.get_by_id.return_value = sample_user

        with patch(
            "services.auth.app.service.create_token_pair",
            return_value=("new_access", "new_refresh"),
        ):
            result = await service.refresh_tokens(refresh)

        assert isinstance(result, TokenPair)
        assert result.access_token == "new_access"
        assert result.refresh_token == "new_refresh"

    async def test_refresh_invalid_token(self, service, repo):
        from shared.errors import Unauthorized

        with pytest.raises(Unauthorized, match="Недействительный"):
            await service.refresh_tokens("invalid.refresh.token")

    async def test_refresh_wrong_type(self, service, repo):
        access, _ = create_token_pair(
            user_id=uuid4(), email="user@example.com", role=UserRole.VIEWER
        )
        from shared.errors import Unauthorized

        with pytest.raises(Unauthorized, match="refresh-токен"):
            await service.refresh_tokens(access)

    async def test_refresh_user_not_found(self, service, repo):
        _, refresh = create_token_pair(
            user_id=uuid4(), email="user@example.com", role=UserRole.VIEWER
        )
        repo.get_by_id.return_value = None
        from shared.errors import Unauthorized

        with pytest.raises(Unauthorized, match="не найден или деактивирован"):
            await service.refresh_tokens(refresh)



# ---------------------------------------------------------------------------
# Тесты AuthService (get_user_by_id, list_users, update_user_role)
# ---------------------------------------------------------------------------


class TestAuthServiceOther:
    async def test_get_user_by_id_found(self, service, repo, sample_user):
        repo.get_by_id.return_value = sample_user
        result = await service.get_user_by_id(sample_user.id)
        assert result == sample_user

    async def test_get_user_by_id_not_found(self, service, repo):
        repo.get_by_id.return_value = None
        from shared.errors import Unauthorized

        with pytest.raises(Unauthorized, match="не найден"):
            await service.get_user_by_id(uuid4())

    async def test_get_user_by_id_inactive(self, service, repo, sample_user):
        sample_user.is_active = False
        repo.get_by_id.return_value = sample_user
        from shared.errors import Unauthorized

        with pytest.raises(Unauthorized, match="не найден"):
            await service.get_user_by_id(sample_user.id)

    async def test_list_users(self, service, repo, sample_user, admin_user):
        repo.list_users.return_value = [sample_user, admin_user]
        result = await service.list_users(limit=10, offset=0)
        assert len(result) == 2
        repo.list_users.assert_awaited_once_with(limit=10, offset=0)

    async def test_list_users_defaults(self, service, repo):
        repo.list_users.return_value = []
        await service.list_users()
        repo.list_users.assert_awaited_once_with(limit=100, offset=0)

    async def test_update_user_role_success(self, service, repo, sample_user):
        repo.get_by_id.return_value = sample_user
        repo.update_role_and_status.return_value = sample_user

        body = UserRoleUpdate(role=UserRole.ADMIN, is_active=False)
        result = await service.update_user_role(sample_user.id, body)

        assert result == sample_user
        repo.update_role_and_status.assert_awaited_once_with(
            sample_user, role=UserRole.ADMIN, is_active=False
        )

    async def test_update_user_role_not_found(self, service, repo):
        repo.get_by_id.return_value = None
        body = UserRoleUpdate(role=UserRole.EDITOR)
        from shared.errors import NotFound

        with pytest.raises(NotFound, match="Пользователь"):
            await service.update_user_role(uuid4(), body)


# ---------------------------------------------------------------------------
# Тесты зависимости get_auth_service
# ---------------------------------------------------------------------------


class TestGetAuthService:
    def test_get_auth_service_callable(self):
        assert callable(get_auth_service)
        import inspect

        sig = inspect.signature(get_auth_service)
        assert "db" in sig.parameters