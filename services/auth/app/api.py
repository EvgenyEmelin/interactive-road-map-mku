import uuid
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from shared.errors import Forbidden, Unauthorized

from .models import User, UserRole
from .schemas import RefreshRequest, TokenPair, UserLogin, UserRead, UserRegister, UserRoleUpdate
from .security import decode_token
from .service import AuthService, get_auth_service

router = APIRouter(prefix="/auth", tags=["auth"])
ServiceDep = Annotated[AuthService, Depends(get_auth_service)]
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    service: ServiceDep,
) -> User:
    if credentials is None:
        raise Unauthorized("Требуется заголовок Authorization: Bearer <token>")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError as err:
        raise Unauthorized("Недействительный или просроченный access-токен") from err

    if payload.get("type") != "access":
        raise Unauthorized("Ожидается access-токен")

    return await service.get_user_by_id(uuid.UUID(payload["sub"]))


async def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != UserRole.ADMIN:
        raise Forbidden("Доступ разрешён только администраторам")
    return current_user


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(body: UserRegister, service: ServiceDep) -> User:
    return await service.register(body)


@router.post("/login", response_model=TokenPair)
async def login(body: UserLogin, service: ServiceDep) -> TokenPair:
    return await service.login(body)


@router.post("/refresh", response_model=TokenPair)
async def refresh(body: RefreshRequest, service: ServiceDep) -> TokenPair:
    return await service.refresh_tokens(body.refresh_token)


@router.get("/me", response_model=UserRead)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user


@router.get("/users", response_model=list[UserRead], dependencies=[Depends(require_admin)])
async def list_users(
    service: ServiceDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> list[User]:
    return await service.list_users(limit=limit, offset=offset)


@router.patch(
    "/users/{user_id}/role",
    response_model=UserRead,
    dependencies=[Depends(require_admin)],
)
async def update_user_role(
    user_id: uuid.UUID, body: UserRoleUpdate, service: ServiceDep
) -> User:
    return await service.update_user_role(user_id, body)
