"""Chat area widget."""

from typing import Any, Dict, List

from textual.containers import Container
from textual.reactive import reactive

from .chat_message import ChatMessage


class ChatArea(Container):
    """Container for displaying chat messages."""

    messages: reactive[List[Dict[str, Any]]] = reactive([])

    def watch_messages(self, messages: List[Dict[str, Any]]) -> None:
        """Watch for changes to messages and update display."""
        self.remove_children()
        for message in messages:
            self.mount(ChatMessage(**message))
        self.scroll_end(animate=False)
