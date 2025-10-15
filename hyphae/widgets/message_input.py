"""Message input widget."""

from textual.app import ComposeResult
from textual.containers import Container
from textual.widgets import Button, Input


class MessageInput(Container):
    """Container for message input and send button."""

    def compose(self) -> ComposeResult:
        """Compose the input area."""
        yield Input(placeholder="Type your message...", id="message-input")
        yield Button("Send", id="send-button", variant="primary")
