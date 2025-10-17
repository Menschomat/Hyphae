"""Chat message widget."""

from typing import Any

from textual.app import ComposeResult
from textual.widgets import Label, Static


class ChatMessage(Static):
    """A single chat message widget."""

    def __init__(
        self,
        message: str,
        sender: str = "Unknown Sender",
        timestamp: str = "",
        **kwargs: Any,
    ) -> None:
        super().__init__()
        self.message = message
        self.sender = sender
        self.timestamp = timestamp
        # Accept and ignore additional kwargs (like commit_sha)

    def compose(self) -> ComposeResult:
        """Compose the chat message layout."""
        yield Label(f"[bold]{self.sender}[/bold] {self.timestamp}")
        yield Static(self.message, classes="message-content")
