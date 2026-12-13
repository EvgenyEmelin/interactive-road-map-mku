import time
from dataclasses import dataclass, field

from gigachat.models import ChatMessage

SESSION_TTL_SECONDS = 2 * 60 * 60  # 2 часа
MAX_HISTORY_MESSAGES = 20

@dataclass
class SessionEntry:
    messages: list[ChatMessage] = field(default_factory=list)
    updated_at: float = field(default_factory=time.time)

_sessions: dict[str, SessionEntry] = {}

def _cleanup_expired() -> None:
    now = time.time()
    expired = [sid for sid, entry in _sessions.items() if now - entry.updated_at > SESSION_TTL_SECONDS]
    for sid in expired:
        _sessions.pop(sid, None)

def get_history(session_id: str) -> list[ChatMessage]:
    _cleanup_expired()
    entry = _sessions.get(session_id)
    if not entry:
        return []
    entry.updated_at = time.time()
    return list(entry.messages)

def save_turn(session_id: str, user_text: str, assistant_text: str) -> None:
    _cleanup_expired()
    entry = _sessions.setdefault(session_id, SessionEntry())
    entry.messages.append(ChatMessage(role="user", content=user_text))
    entry.messages.append(ChatMessage(role="assistant", content=assistant_text))
    if len(entry.messages) > MAX_HISTORY_MESSAGES:
        entry.messages = entry.messages[-MAX_HISTORY_MESSAGES:]
    entry.updated_at = time.time()

def clear_history(session_id: str) -> None:
    _sessions.pop(session_id, None)
