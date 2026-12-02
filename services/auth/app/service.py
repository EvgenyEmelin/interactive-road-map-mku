import uuid
from typing import Annotated

import jwt
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db import get_session
from shared.errors import BadRequest, Forbidden, NotFound, Unauthorized

from .models import User, UserRole
from .repository import UserRepository
from .schemas import TokenPair, UserLogin, UserRegister, UserRoleUpdate
from .security import create_token_pair, decode_token, hash_password, verify_password


class AuthService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    async def register(self, body: UserRegister) -> User:
        existing = await self.repo.get_by_email(body.email)
        if existing is not None:
            raise BadRequest("Пользователь с таким email уже зарегистрирован")
        return await self.repo.create(
            email=body.email,
            full_name=body.full_name.strip(),
            hashed_password=hash_password(body.password),
            role=UserRole.VIEWER,
        )

    async def login(self, body: UserLogin) -> TokenPair:
        user = await self.repo.get_by_email(body.email)
        if user is None or not verify_password(body.password, user.hashed_password):
            raise Unauthorized("Неверный email или пароль")
        if not user.is_active:
            raise Forbidden("Учётная запись деактивирована")

        access, refresh = create_token_pair(user.id, user.email, user.role)
        return TokenPair(access_token=access, refresh_token=refresh)

    async def refresh_tokens(self, refresh_token: str) -> TokenPair:
        try:
            payload = decode_token(refresh_token)
        except jwt.PyJWTError as err:
            raise Unauthorized("Недействительный или просроченный refresh-токен") from err

        if payload.get("type") != "refresh":
            raise Unauthorized("Ожидается refresh-токен")

        user_id = uuid.UUID(payload["sub"])
        user = await self.repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise Unauthorized("Пользователь не найден или деактивирован")

        access, refresh = create_token_pair(user.id, user.email, user.role)
        return TokenPair(access_token=access, refresh_token=refresh)

    async def get_user_by_id(self, user_id: uuid.UUID) -> User:
        user = await self.repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise Unauthorized("Пользователь не найден или деактивирован")
        return user

    async def list_users(self, limit: int = 100, offset: int = 0) -> list[User]:
        return await self.repo.list_users(limit=limit, offset=offset)

    async def update_user_role(self, target_user_id: uuid.UUID, body: UserRoleUpdate) -> User:
        user = await self.repo.get_by_id(target_user_id)
        if user is None:
            raise NotFound("Пользователь")
        return await self.repo.update_role_and_status(
            user, role=body.role, is_active=body.is_active
        )


def get_auth_service(db: Annotated[AsyncSession, Depends(get_session)]) -> AuthService:
    return AuthService(UserRepository(db))
