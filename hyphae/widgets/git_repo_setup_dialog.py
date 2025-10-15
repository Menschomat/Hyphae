"""Git repository setup dialog widget."""

import logging

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.screen import Screen
from textual.widgets import Button, Input, Label, Static

from hyphae.config import CSS_PATH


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
