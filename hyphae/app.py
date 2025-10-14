"""Textual UI application for Hyphae chat system."""

import os
from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Container, Vertical
from textual.widgets import Header, Footer, Static, Input, Button, Label
from textual.reactive import reactive
from textual import events


class ChatMessage(Static):
    """A single chat message widget."""
    
    def __init__(self, message: str, sender: str = "You", timestamp: str = ""):
        super().__init__()
        self.message = message
        self.sender = sender
        self.timestamp = timestamp
    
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


class HyphaeApp(App):
    """Main Hyphae Textual application."""
    
    CSS_PATH = "styles.css"
    
    def __init__(self):
        super().__init__()
        self.messages = []
    
    @classmethod
    def get_css_path(cls) -> str:
        """Get the path to the CSS file."""
        # Get the directory where this module is located
        module_dir = Path(__file__).parent
        css_path = module_dir / cls.CSS_PATH
        return str(css_path)
    
    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
        ("ctrl+n", "new_chat", "New Chat"),
        ("f1", "help", "Help"),
    ]
    
    
    def compose(self) -> ComposeResult:
        """Compose the main application layout."""
        yield Header()
        yield ChatArea(id="chat-area")
        yield MessageInput(id="input-area")
        yield Footer()
    
    def on_mount(self) -> None:
        """Called when app is mounted."""
        self.title = "Hyphae - Git-Based Chat"
        self.sub_title = "Branching conversations"
        
        # Add some sample messages
        self.messages = [
            {"message": "Welcome to Hyphae!", "sender": "System", "timestamp": "12:00"},
            {"message": "This is a Git-based chat system concept.", "sender": "System", "timestamp": "12:01"},
            {"message": "Type a message below to get started!", "sender": "System", "timestamp": "12:02"},
        ]
        self.query_one("#chat-area").messages = self.messages
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "send-button":
            self.send_message()
    
    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission (Enter key)."""
        if event.input.id == "message-input":
            self.send_message()
    
    def send_message(self) -> None:
        """Send the current message."""
        input_widget = self.query_one("#message-input")
        message_text = input_widget.value.strip()
        
        if message_text:
            # Add message to chat
            new_message = {
                "message": message_text,
                "sender": "You",
                "timestamp": "Now"
            }
            self.messages.append(new_message)
            self.query_one("#chat-area").messages = self.messages
            
            # Clear input
            input_widget.value = ""
            input_widget.focus()
    
    def action_new_chat(self) -> None:
        """Create a new chat (placeholder action)."""
        self.notify("New chat feature coming soon!", severity="information")
    
    def action_help(self) -> None:
        """Show help information."""
        self.notify(
            "Hyphae Help:\n"
            "• Type messages and press Enter or click Send\n"
            "• Ctrl+N: New Chat\n"
            "• Ctrl+Q: Quit\n"
            "• F1: This help",
            timeout=10
        )


def run_app() -> None:
    """Run the Hyphae Textual application."""
    app = HyphaeApp()
    app.run()


if __name__ == "__main__":
    run_app()