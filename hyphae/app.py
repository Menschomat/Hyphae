"""Textual UI application for Hyphae chat system."""

import os
from pathlib import Path
from datetime import datetime

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Button
from textual import events

from hyphae.git_integration import get_chat_messages, add_chat_message, get_chat_repository
from hyphae.widgets import ChatArea, MessageInput


class HyphaeApp(App):
    """Main Hyphae Textual application."""
    
    CSS_PATH = "styles.css"
    
    def __init__(self):
        super().__init__()
        self.messages = []
        self.current_branch = "main"
    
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
        self.sub_title = f"Branch: {self.current_branch}"
        
        # Load messages from git repository
        self.messages = get_chat_messages(self.current_branch)
        
        # If no messages, add welcome message
        if not self.messages:
            welcome_commit = add_chat_message(
                "Welcome to Hyphae! This is a Git-based chat system where messages are stored as empty commits.",
                "System",
                self.current_branch
            )
            self.messages = get_chat_messages(self.current_branch)
        
        self.query_one("#chat-area").messages = self.messages

        # Set up periodic remote check (every 30 seconds)
        self.set_interval(30, self.check_for_remote_updates)
    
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
            # Add message as git commit
            commit_sha = add_chat_message(message_text, "You", self.current_branch)
            
            # Reload messages from git to get updated list with proper timestamps
            self.messages = get_chat_messages(self.current_branch)
            self.query_one("#chat-area").messages = self.messages
            
            # Clear input
            input_widget.value = ""
            input_widget.focus()
            
            # Show commit info in notification
            self.notify(f"Message committed as {commit_sha[:8]}", severity="information")

    def check_for_remote_updates(self) -> None:
        """Checks remote repository for updates and pulls if necessary."""
        repo = get_chat_repository()
        
        if not repo.has_remote():
            return

        if repo.is_pull_needed(branch=self.current_branch):
            self.notify("Remote updates detected. Pulling changes...", severity="warning")
            if repo.pull_changes(branch=self.current_branch):
                self.messages = get_chat_messages(self.current_branch)
                self.query_one("#chat-area").messages = self.messages
                self.notify("Successfully pulled remote changes.", severity="information")
            else:
                self.notify("Failed to pull remote changes.", severity="error")
        
    def action_new_chat(self) -> None:
        """Create a new chat branch."""
        repo = get_chat_repository()
        branch_count = len(repo.list_branches())
        new_branch = f"chat-{branch_count + 1}"
        
        if repo.create_branch(new_branch, self.current_branch):
            self.current_branch = new_branch
            self.sub_title = f"Branch: {self.current_branch}"
            self.messages = get_chat_messages(self.current_branch)
            self.query_one("#chat-area").messages = self.messages
            self.notify(f"Created new chat branch: {new_branch}", severity="information")
        else:
            self.notify("Failed to create new branch", severity="error")
    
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