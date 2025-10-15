"""Textual UI widgets for Hyphae chat system."""

# Import all widgets from the widgets package
from .widgets.chat_area import ChatArea
from .widgets.chat_message import ChatMessage
from .widgets.git_repo_setup_dialog import GitRepoSetupDialog
from .widgets.message_input import MessageInput
from .widgets.new_chat_dialog import NewChatDialog

__all__ = [
    "ChatArea",
    "ChatMessage",
    "GitRepoSetupDialog",
    "MessageInput",
    "NewChatDialog",
]
