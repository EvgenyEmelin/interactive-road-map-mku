import os
import uuid
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .errors import Forbidden, Unauthorized

JWT_SECRET = os.getenv("JWT_SECRET", "CHANGE_ME_SUPER_SECRET_KEY_32_CHARS_MIN")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class TokenUser:
    id: uuid.UUID
    email: str
    role: str


def get_current_token_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> TokenUser:
    if credentials is None:
        raise Unauthorized("Требуется заголовок Authorization: Bearer <token>")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as err:
        raise Unauthorized("Недействительный или просроченный access-токен") from err

    if payload.get("type") != "access":
        raise Unauthorized("Ожидается access-токен")

    return TokenUser(
        id=uuid.UUID(payload["sub"]),
        email=payload.get("email", ""),
        role=payload.get("role", "viewer"),
    )


def require_roles(*allowed_roles: str):
    def _dependency(user: Annotated[TokenUser, Depends(get_current_token_user)]) -> TokenUser:
        if user.role not in allowed_roles:
            raise Forbidden(f"Требуется одна из ролей: {', '.join(allowed_roles)}")
        return user

    return _dependency


RequireEditor = Depends(require_roles("editor", "admin"))
RequireAdmin = Depends(require_roles("admin"))
