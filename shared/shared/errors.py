from fastapi import HTTPException, status


class AppError(HTTPException):
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict | None = None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            detail={"message": message, "details": details or {}},
        )


class BadRequest(AppError):
    def __init__(self, message: str = "Некорректный запрос") -> None:
        super().__init__(message, status.HTTP_400_BAD_REQUEST)


class NotFound(AppError):
    def __init__(self, what: str = "Объект") -> None:
        super().__init__(f"{what} не найден", status.HTTP_404_NOT_FOUND)


class Conflict(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status.HTTP_409_CONFLICT)


class Unauthorized(AppError):
    def __init__(self, message: str = "Требуется авторизация") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED)


class Forbidden(AppError):
    def __init__(self, message: str = "Недостаточно прав доступа") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN)
