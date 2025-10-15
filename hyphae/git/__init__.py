"""Git module for Hyphae."""

from .integration import (
    GitChatRepository,
    add_chat_message,
    create_chat_repository,
    get_chat_messages,
    get_chat_repository,
    push_if_remote_exists,
)
from .repository import GitRepository

__all__ = [
    "GitRepository",
    "GitChatRepository",
    "get_chat_repository",
    "create_chat_repository",
    "add_chat_message",
    "get_chat_messages",
    "push_if_remote_exists",
]
