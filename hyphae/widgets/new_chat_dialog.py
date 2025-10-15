"""New chat dialog widget."""

import logging
import re

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.screen import Screen
from textual.widgets import Button, Input, Label, Static

# from hyphae.config import CSS_PATH


class NewChatDialog(Screen):
    """A modal dialog screen for creating a new chat/branch."""

    CSS_PATH = "../styles.tcss"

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
