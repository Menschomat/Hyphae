"""Git integration module for Hyphae chat system using pygit2."""

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pygit2

from hyphae.utils.config import get_repo_path

from .repository import GitRepository

# Constants
CHAT_COMMIT_PREFIX = "Chat: "
INITIAL_COMMIT_MESSAGE = "Initial commit: Hyphae chat repository"
SYSTEM_AUTHOR_NAME = "Hyphae System"
SYSTEM_AUTHOR_EMAIL = "system@hyphae"
DEFAULT_SENDER = "You"
UNKNOWN_SENDER = "Unknown"
BRANCH_REF_PREFIX = "refs/heads/"
README_CONTENT = """# Hyphae Chat Repository

This repository stores chat messages as Git commits.
"""


@dataclass
class ChatMessage:
    """Represents a chat message with metadata."""

    message: str
    sender: str
    timestamp: str
    commit_sha: str


class GitChatError(Exception):
    """Custom exception for Git chat repository errors."""

    pass


class GitChatRepository(GitRepository):
    """Git repository manager for chat messages using empty commits."""

    def __init__(
        self, repo_path: Optional[str] = None, clone_url: Optional[str] = None
    ) -> None:
        """Initialize the git chat repository.

        Args:
            repo_path: Path to the git repository
            clone_url: URL to clone from (if None, creates local repo)
        """
        super().__init__(repo_path or str(get_repo_path()), clone_url)
        logging.info(f"Using chat repository at: {self.repo_path}")

    def _create_initial_commit(self) -> None:
        """Create initial commit for the chat repository."""
        if not self.repo:
            return

        # Create README file
        readme_path = self.repo_path / "README.md"
        readme_path.write_text(README_CONTENT)

        # Stage and commit the README
        index = self.repo.index
        index.add("README.md")
        index.write()

        # Create initial commit
        author = pygit2.Signature(SYSTEM_AUTHOR_NAME, SYSTEM_AUTHOR_EMAIL)
        tree = index.write_tree()
        self.repo.create_commit(
            "HEAD",
            author,
            author,
            INITIAL_COMMIT_MESSAGE,
            tree,
            [],
        )

    def add_message(
        self,
        message: str,
        sender: str = DEFAULT_SENDER,
        branch: Optional[str] = None,
    ) -> str:
        """Add a chat message as an empty commit.

        Args:
            message: The chat message content
            sender: Who sent the message
            branch: Git branch to commit to (if None, uses current branch)

        Returns:
            Commit SHA of the created commit

        Raises:
            GitChatError: If repository is not initialized or commit fails
        """
        if not self.repo:
            raise GitChatError("Repository not initialized")

        # If branch is specified, switch to it first
        if branch:
            self._ensure_branch(branch)
            if not self.switch_branch(branch):
                raise GitChatError(f"Failed to switch to branch '{branch}'")

        # Create commit metadata with timezone-aware timestamp
        timestamp = datetime.now(timezone.utc).isoformat()
        commit_message = self._format_commit_message(
            message, sender, timestamp
        )

        # Get current HEAD
        try:
            head_ref = self.repo.head
            parent = [head_ref.target]
        except pygit2.GitError:
            parent = []

        # Create empty tree (no file changes)
        builder = self.repo.TreeBuilder()
        tree = builder.write()

        # Create the commit
        author = pygit2.Signature(sender, f"{sender.lower()}@hyphae")
        try:
            commit_oid = self.repo.create_commit(
                "HEAD",  # Commit to current HEAD
                author,
                author,
                commit_message,
                tree,
                parent,
            )
        except pygit2.GitError as e:
            raise GitChatError(f"Failed to create commit: {e}") from e

        return str(commit_oid)

    def _format_commit_message(
        self, message: str, sender: str, timestamp: str
    ) -> str:
        """Format the commit message with chat metadata using JSON."""
        data = {"sender": sender, "message": message, "timestamp": timestamp}
        return f"{CHAT_COMMIT_PREFIX}{json.dumps(data, separators=(',', ':'))}"

    def get_messages(
        self, branch: Optional[str] = None, limit: Optional[int] = None
    ) -> List[ChatMessage]:
        """Get chat messages from git commits.

        Args:
            branch: Git branch to read from (if None, uses current branch)
            limit: Maximum number of messages to return

        Returns:
            List of chat messages with metadata

        Raises:
            GitChatError: If branch doesn't exist or repo not initialized
        """
        if not self.repo:
            return []

        # Get branch reference
        try:
            branch_ref = (
                self.repo.head
                if branch is None
                else self.repo.lookup_reference(f"{BRANCH_REF_PREFIX}{branch}")
            )
        except KeyError:
            raise GitChatError(f"Branch '{branch}' does not exist")

        # Walk commits and parse messages in one pass
        walker = self.repo.walk(branch_ref.target, pygit2.enums.SortMode.TIME)
        messages = []

        for commit in walker:
            # Skip initial commits
            if INITIAL_COMMIT_MESSAGE in commit.message:
                continue

            message_data = self._parse_commit_message(commit)
            if message_data:
                messages.append(message_data)

        # Sort by timestamp and apply limit
        messages.sort(key=lambda m: m.timestamp)
        if limit:
            messages = messages[:limit]

        return messages

    def create_branch(
        self, branch_name: str, from_branch: Optional[str] = None
    ) -> bool:
        """Create a new orphan branch for chat messages.

        Chat branches are always orphan branches to keep messages separate.
        The from_branch parameter is ignored for chat repositories.

        Args:
            branch_name: Name of the new branch
            from_branch: Ignored - chat branches are always orphan

        Returns:
            True if successful, False otherwise

        Raises:
            GitChatError: If branch creation fails
        """
        try:
            # Always create orphan branch for chat messages
            return super().create_branch(branch_name, None)
        except RuntimeError as e:
            raise GitChatError(
                f"Failed to create branch '{branch_name}': {e}"
            ) from e

    def _parse_commit_message(
        self, commit: pygit2.Commit
    ) -> Optional[ChatMessage]:
        """Parse commit message to extract chat data using JSON."""
        if not commit.message.startswith(CHAT_COMMIT_PREFIX):
            return None

        try:
            prefix_len = len(CHAT_COMMIT_PREFIX)
            json_data = commit.message[prefix_len:].strip()
            data = json.loads(json_data)
        except json.JSONDecodeError:
            return None

        return ChatMessage(
            message=data.get("message", ""),
            sender=data.get("sender", UNKNOWN_SENDER),
            timestamp=data.get("timestamp", str(commit.commit_time)),
            commit_sha=str(commit.id),
        )


# Global instance for easy access
_chat_repo: Optional[GitChatRepository] = None


def get_chat_repository() -> GitChatRepository:
    """Get or create the global chat repository instance."""
    global _chat_repo
    if _chat_repo is None:
        # Check if repository exists before creating
        repo_path = Path(get_repo_path())
        if not repo_path.exists():
            # Don't create repository automatically - let the app handle setup
            _chat_repo = GitChatRepository.__new__(GitChatRepository)
            _chat_repo.repo_path = repo_path
            _chat_repo.repo = None
        else:
            _chat_repo = GitChatRepository()
    return _chat_repo


def create_chat_repository(
    clone_url: Optional[str] = None,
) -> GitChatRepository:
    """Create a new chat repository instance, either cloned or local."""
    global _chat_repo
    _chat_repo = GitChatRepository(clone_url=clone_url)
    return _chat_repo


def add_chat_message(
    message: str, sender: str = DEFAULT_SENDER, branch: str = "main"
) -> str:
    """Add a chat message to the repository.

    Args:
        message: The chat message
        sender: Who sent the message
        branch: Branch to commit to

    Returns:
        Commit SHA

    Raises:
        GitChatError: If message cannot be added
    """
    try:
        repo = get_chat_repository()
        commit_sha = repo.add_message(message, sender, branch)
        push_if_remote_exists()
        return commit_sha
    except Exception as e:
        raise GitChatError(f"Failed to add chat message: {e}") from e


def get_chat_messages(
    branch: Optional[str] = None, limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Get chat messages from the repository.

    Args:
        branch: Branch to read from (if None, uses current branch)
        limit: Maximum number of messages

    Returns:
        List of chat messages as dictionaries
    """
    repo = get_chat_repository()
    messages = repo.get_messages(branch, limit)
    return [message.__dict__ for message in messages]


def push_if_remote_exists() -> None:
    """Push changes to the remote if one is configured.

    Raises:
        GitChatError: If push operations fail critically
    """
    repo = get_chat_repository()
    if not repo.has_remote():
        logging.info("No remote configured. Skipping push.")
        return

    logging.info("Remote found. Pulling latest changes...")
    pull_success = repo.pull_changes()
    if pull_success:
        logging.info("Pull successful. Pushing changes...")
    else:
        logging.warning("Pull failed. Attempting push anyway...")

    success = repo.push_changes()
    if success:
        logging.info("Push successful.")
    else:
        logging.error("Push failed.")
        raise GitChatError("Failed to push changes to remote")
