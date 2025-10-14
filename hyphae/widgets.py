"""Textual UI widgets for Hyphae chat system."""

from textual.app import ComposeResult
from textual.containers import Container
from textual.widgets import Static, Input, Button, Label
from textual.reactive import reactive


class ChatMessage(Static):
    """A single chat message widget."""
    
    def __init__(self, message: str, sender: str = "You", timestamp: str = "", **kwargs):
        super().__init__()
        self.message = message
        self.sender = sender
        self.timestamp = timestamp
        # Accept and ignore additional kwargs (like commit_sha)
    
    def compose(self) -> ComposeResult:
        """Compose the chat message layout."""
        yield Label(f"[bold]{self.sender}[/bold] {self.timestamp}")
        yield Static(self.message, classes="message-content")


class ChatArea(Container):
    """Container for displaying chat messages."""
    
    messages = reactive([])
    
    def watch_messages(self, messages: list) -> None:
        """Watch for changes to messages and update display."""
        self.remove_children()
        for message in messages:
            self.mount(ChatMessage(**message))
        self.scroll_end(animate=False)


class MessageInput(Container):
    """Container for message input and send button."""
    
    def compose(self) -> ComposeResult:
        """Compose the input area."""
        yield Input(placeholder="Type your message...", id="message-input")
        yield Button("Send", id="send-button", variant="primary")