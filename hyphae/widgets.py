"""Textual UI widgets for Hyphae chat system."""

import logging
import re
from typing import Any, Dict, List

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.reactive import reactive
from textual.screen import Screen
from textual.widgets import Button, Input, Label, Static

from hyphae.config import CSS_PATH


class ChatMessage(Static):
    """A single chat message widget."""

    def __init__(
        self,
        message: str,
        sender: str = "You",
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


class ChatArea(Container):
    """Container for displaying chat messages."""

    messages: reactive[List[Dict[str, Any]]] = reactive([])

    def watch_messages(self, messages: List[Dict[str, Any]]) -> None:
        """Watch for changes to messages and update display."""
        self.remove_children()
        for message in messages:
            self.mount(ChatMessage(**message))
        self.scroll_end(animate=False)


class NewChatDialog(Screen):
    """A modal dialog screen for creating a new chat/branch."""

    CSS_PATH = CSS_PATH

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog-container"):
            yield Static(
                "Enter Chat Name (Git Branch Name):", classes="dialog-title"
            )
            yield Input(
                placeholder="e.g., feature/new-chat", id="new-chat-input"
            )
            yield Label("", id="error-label", classes="error-message")
            with Container(classes="dialog-buttons"):
                yield Button(
                    "Create", id="create-chat-button", variant="primary"
                )
                yield Button("Cancel", id="cancel-chat-button")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        logging.debug(
            f"NewChatDialog: Button pressed with ID: {event.button.id}"
        )
        error_label = self.query_one("#error-label", Label)
        error_label.update("")  # Clear previous error

        if event.button.id == "cancel-chat-button":
            logging.debug("NewChatDialog: Dismissing (Cancel)")
            self.app.pop_screen()
        elif event.button.id == "create-chat-button":
            logging.debug("NewChatDialog: Attempting to create chat.")
            input_widget = self.query_one("#new-chat-input", Input)
            branch_name = input_widget.value.strip()

            if not branch_name:
                logging.debug("NewChatDialog: Validation failed - empty name.")
                error_label.update("Branch name cannot be empty.")
                return
            # Basic Git branch name validation (alphanumeric, hyphens,
            # underscores, forward slashes)
            if (
                not re.match(r"^[a-zA-Z0-9_\-./]+$", branch_name)
                or ".." in branch_name
                or branch_name.startswith("/")
                or branch_name.endswith("/")
            ):
                error_label.update("Invalid branch name.")
                return

            logging.debug(
                "NewChatDialog: Validation successful. "
                f"Dismissing with result: {branch_name}"
            )
            # Validation successful, dismiss with the branch name
            # (Note: existing branches are allowed
            # - the app will switch to them)
            self.dismiss(branch_name)

    def on_mount(self) -> None:
        self.query_one("#new-chat-input", Input).focus()


class GitRepoSetupDialog(Screen):
    """A modal dialog screen for setting up a git repository."""

    CSS_PATH = CSS_PATH

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog-container"):
            yield Static("No Git Repository Found", classes="dialog-title")
            yield Static(
                "Enter the Git URL to clone a repository, or leave empty"
                " to create a local repository:",
                classes="dialog-subtitle",
            )
            yield Input(
                placeholder="https://github.com/user/repo.git",
                id="git-url-input",
            )
            yield Label("", id="error-label", classes="error-message")
            with Container(classes="dialog-buttons"):
                yield Button(
                    "Clone Repository",
                    id="clone-repo-button",
                    variant="primary",
                )
                yield Button("Create Local", id="create-local-button")
                yield Button("Cancel", id="cancel-setup-button")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        logging.debug(
            f"GitRepoSetupDialog: Button pressed with ID: {event.button.id}"
        )
        error_label = self.query_one("#error-label", Label)
        error_label.update("")  # Clear previous error

        if event.button.id == "cancel-setup-button":
            logging.debug("GitRepoSetupDialog: Dismissing (Cancel)")
            self.app.pop_screen()
        elif event.button.id == "create-local-button":
            logging.debug("GitRepoSetupDialog: Creating local repository")
            self.dismiss({"action": "create_local"})
        elif event.button.id == "clone-repo-button":
            logging.debug("GitRepoSetupDialog: Attempting to clone repository")
            input_widget = self.query_one("#git-url-input", Input)
            git_url = input_widget.value.strip()

            if not git_url:
                error_label.update("Git URL cannot be empty for cloning.")
                return

            # Basic URL validation
            if not (
                git_url.startswith("http://")
                or git_url.startswith("https://")
                or git_url.startswith("git@")
            ):
                error_label.update("Invalid Git URL format.")
                return

            logging.debug(
                "GitRepoSetupDialog: Validation successful."
                f" Dismissing with URL: {git_url}"
            )
            self.dismiss({"action": "clone", "url": git_url})

    def on_mount(self) -> None:
        self.query_one("#git-url-input", Input).focus()


class MessageInput(Container):
    """Container for message input and send button."""

    def compose(self) -> ComposeResult:
        """Compose the input area."""
        yield Input(placeholder="Type your message...", id="message-input")
        yield Button("Send", id="send-button", variant="primary")
