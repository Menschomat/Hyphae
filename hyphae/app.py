"""Textual UI application for Hyphae chat system."""

import logging

from textual.app import App, ComposeResult
from textual.widgets import Button, Footer, Header, Input

from hyphae.git import (
    add_chat_message,
    create_chat_repository,
    get_chat_messages,
    get_chat_repository,
)
from hyphae.utils.config import get_fetch_interval
from hyphae.widgets import (
    ChatArea,
    GitRepoSetupDialog,
    MessageInput,
    NewChatDialog,
)


class HyphaeApp(App):
    """Main Hyphae Textual application."""

    CSS_PATH = "styles.tcss"

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[dict] = []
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

        # Check if repository exists, if not show setup dialog
        repo = get_chat_repository()
        if not repo.repo_path.exists() or not repo.repo:
            self.push_screen(
                GitRepoSetupDialog(), self.handle_repo_setup_result
            )
            return

        # Load messages from git repository
        self.messages = get_chat_messages(self.current_branch)

        # If no messages, add welcome message
        if not self.messages:
            add_chat_message(
                "Welcome to Hyphae! This is a Git-based chat system where "
                "messages are stored as empty commits.",
                "System",
                self.current_branch,
            )
            self.messages = get_chat_messages(self.current_branch)

        self.query_one("#chat-area", ChatArea).messages = self.messages

        # Set up periodic remote check
        fetch_interval = get_fetch_interval()
        self.set_interval(fetch_interval, self.check_for_remote_updates)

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
        input_widget = self.query_one("#message-input", Input)
        message_text = input_widget.value.strip()

        if message_text:
            # Add message as git commit
            commit_sha = add_chat_message(
                message_text, "You", self.current_branch
            )

            # Reload messages from git to get updated list with proper
            # timestamps
            self.messages = get_chat_messages(self.current_branch)
            self.query_one("#chat-area", ChatArea).messages = self.messages

            # Clear input
            input_widget.value = ""  # type: ignore
            input_widget.focus()

            # Show commit info in notification
            self.notify(
                f"Message committed as {commit_sha[:8]}",
                severity="information",
            )

    def check_for_remote_updates(self) -> None:
        """Checks remote repository for updates and pulls if necessary."""
        repo = get_chat_repository()

        if not repo.has_remote():
            return
        logging.debug("Remote configured - Fetching changes")
        if repo.is_pull_needed(branch=self.current_branch):
            self.notify(
                "Remote updates detected. Pulling changes...",
                severity="warning",
            )
            if repo.pull_changes(branch=self.current_branch):
                self.messages = get_chat_messages(self.current_branch)
                self.query_one("#chat-area", ChatArea).messages = self.messages
                self.notify(
                    "Successfully pulled remote changes.",
                    severity="information",
                )
            else:
                self.notify("Failed to pull remote changes.", severity="error")

    def action_new_chat(self) -> None:
        """Show dialog to create a new chat branch."""
        self.push_screen(NewChatDialog(), self.handle_new_chat_result)

    def handle_new_chat_result(self, new_branch_name: str | None) -> None:
        """Handle the result from the NewChatDialog."""
        logging.debug(f"App: Received NewChatDialog result: {new_branch_name}")

        if not new_branch_name:
            # User cancelled or submitted empty string
            return

        repo = get_chat_repository()

        # Check if branch already exists
        if repo.branch_exists(new_branch_name):
            # Switch to existing branch
            if repo.switch_branch(new_branch_name):
                self.current_branch = new_branch_name
                self.sub_title = f"Branch: {self.current_branch}"

                # Reload messages for the existing branch
                self.messages = get_chat_messages(self.current_branch)
                self.query_one("#chat-area", ChatArea).messages = self.messages

                self.notify(
                    f"Switched to existing chat branch: {new_branch_name}",
                    severity="information",
                )
            else:
                self.notify(
                    f"Failed to switch to branch: {new_branch_name}",
                    severity="error",
                    timeout=10,
                )
        else:
            # Create new empty branch (don't inherit from current branch)
            try:
                if repo.create_branch(
                    new_branch_name
                ):  # No from_branch parameter = empty branch
                    # Switch to the new branch
                    if not repo.switch_branch(new_branch_name):
                        self.notify(
                            f"Failed to switch to new branch: "
                            f"{new_branch_name}",
                            severity="error",
                            timeout=10,
                        )
                        return

                    self.current_branch = new_branch_name
                    self.sub_title = f"Branch: {self.current_branch}"

                    # Reload messages (should be empty for a new branch)
                    self.messages = get_chat_messages(self.current_branch)
                    self.query_one("#chat-area", ChatArea).messages = (
                        self.messages
                    )

                    self.notify(
                        f"Created and switched to new empty chat branch: "
                        f"{new_branch_name}",
                        severity="information",
                    )
                else:
                    self.notify(
                        f"Failed to create new branch: {new_branch_name}",
                        severity="error",
                        timeout=10,
                    )
            except RuntimeError as e:
                self.notify(
                    f"Error creating branch: {e}", severity="error", timeout=10
                )

    def handle_repo_setup_result(self, result: dict | None) -> None:
        """Handle the result from the GitRepoSetupDialog."""
        if not result:
            # User cancelled
            self.exit()
            return

        try:
            if result["action"] == "create_local":
                # Create local repository
                create_chat_repository()
                self.notify("Created local repository", severity="information")
            elif result["action"] == "clone":
                # Clone repository
                create_chat_repository(clone_url=result["url"])
                self.notify(
                    f"Successfully cloned repository from {result['url']}",
                    severity="information",
                )

        except RuntimeError as e:
            self.notify(
                f"Failed to set up repository: {e}",
                severity="error",
                timeout=10,
            )
            # Show dialog again
            self.push_screen(
                GitRepoSetupDialog(), self.handle_repo_setup_result
            )
            return
        except Exception as e:
            self.notify(
                f"Unexpected error setting up repository: {e}",
                severity="error",
                timeout=10,
            )
            # Show dialog again
            self.push_screen(
                GitRepoSetupDialog(), self.handle_repo_setup_result
            )
            return

        # Repository is now set up, continue with normal initialization
        self.messages = get_chat_messages(self.current_branch)

        # If no messages, add welcome message
        if not self.messages:
            add_chat_message(
                "Welcome to Hyphae! This is a Git-based chat system where "
                "messages are stored as empty commits.",
                "System",
                self.current_branch,
            )
            self.messages = get_chat_messages(self.current_branch)

        self.query_one("#chat-area", ChatArea).messages = self.messages

        # Set up periodic remote check
        fetch_interval = get_fetch_interval()
        self.set_interval(fetch_interval, self.check_for_remote_updates)

    def action_help(self) -> None:
        """Show help information."""
        self.notify(
            "Hyphae Help:\n"
            "• Type messages and press Enter or click Send\n"
            "• Ctrl+N: New Chat\n"
            "• Ctrl+Q: Quit\n"
            "• F1: This help",
            timeout=10,
        )


def run_app() -> None:
    """Run the Hyphae Textual application."""
    app = HyphaeApp()
    app.run()


if __name__ == "__main__":
    run_app()
