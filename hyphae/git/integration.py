"""Git integration module for Hyphae chat system using pygit2."""

import datetime
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pygit2

from hyphae.utils.config import get_repo_path

from .repository import GitRepository


class GitChatRepository(GitRepository):
    """Git repository manager for chat messages using empty commits."""

    def __init__(
        self, repo_path: Optional[str] = None, clone_url: Optional[str] = None
    ):
        """Initialize the git chat repository.

        Args:
            repo_path: Path to the git repository
            clone_url: URL to clone from (if None, creates local repo)
        """
        if repo_path:
            self.repo_path = Path(repo_path)
        else:
            self.repo_path = Path(get_repo_path())
        logging.info(f"Using repository at: {self.repo_path}")
        self.repo: Optional[pygit2.Repository] = None
        if clone_url:
            self._clone_repository(clone_url)
        else:
            self._initialize_repository()

    def _create_initial_commit(self) -> None:
        """Create initial commit for the repository."""
        if not self.repo:
            return

        # Create README file
        readme_path = self.repo_path / "README.md"
        readme_path.write_text(
            "# Hyphae Chat Repository\n\n"
            "This repository stores chat messages as Git commits.\n"
        )

        # Stage the README
        index = self.repo.index
        index.add("README.md")
        index.write()

        # Create initial commit
        author = pygit2.Signature("Hyphae System", "system@hyphae")
        tree = index.write_tree()
        self.repo.create_commit(
            "HEAD",
            author,
            author,
            "Initial commit: Hyphae chat repository",
            tree,
            [],
        )

    def add_message(
        self, message: str, sender: str = "You", branch: Optional[str] = None
    ) -> str:
        """Add a chat message as an empty commit.

        Args:
            message: The chat message content
            sender: Who sent the message
            branch: Git branch to commit to (if None, uses current branch)

        Returns:
            Commit SHA of the created commit
        """
        if not self.repo:
            raise RuntimeError("Repository not initialized")

        # If branch is specified, switch to it first
        if branch:
            self._ensure_branch(branch)
            self.switch_branch(branch)

        # Create commit metadata
        timestamp = datetime.datetime.now().isoformat()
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
        commit_oid = self.repo.create_commit(
            "HEAD",  # Commit to current HEAD
            author,
            author,
            commit_message,
            tree,
            parent,
        )

        return str(commit_oid)

    def _format_commit_message(
        self, message: str, sender: str, timestamp: str
    ) -> str:
        """Format the commit message with chat metadata using JSON."""
        data = {"sender": sender, "message": message, "timestamp": timestamp}
        return f"Chat: {json.dumps(data)}"

    def get_messages(
        self, branch: Optional[str] = None, limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get chat messages from git commits.

        Args:
            branch: Git branch to read from (if None, uses current branch)
            limit: Maximum number of messages to return

        Returns:
            List of chat messages with metadata
        """
        if not self.repo:
            return []

        # If branch is not specified, use current branch
        if branch is None:
            branch_ref = self.repo.head
        else:
            try:
                branch_ref = self.repo.lookup_reference(f"refs/heads/{branch}")
            except KeyError:
                return []

        # Collect all commits first
        walker = self.repo.walk(branch_ref.target, pygit2.enums.SortMode.TIME)

        all_commits = []
        for commit in walker:
            # Skip initial commit
            if "Initial commit" in commit.message:
                continue
            all_commits.append(commit)

        # Parse messages first to get the actual timestamps
        parsed_messages = []
        for commit in all_commits:
            message_data = self._parse_commit_message(commit)
            if message_data:
                parsed_messages.append(message_data)

        # Sort by the actual timestamp from the commit message (most accurate)
        parsed_messages.sort(key=lambda m: m["timestamp"])

        # Apply limit after sorting
        if limit:
            parsed_messages = parsed_messages[:limit]

        return parsed_messages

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
        """
        # Always create orphan branch for chat messages
        return super().create_branch(branch_name, None)

    def _parse_commit_message(
        self, commit: pygit2.Commit
    ) -> Optional[Dict[str, Any]]:
        """Parse commit message to extract chat data using JSON."""
        lines = commit.message.split("\n")

        if not lines or not lines[0].startswith("Chat: "):
            return None

        try:
            json_data = lines[0][6:].strip()
            data = json.loads(json_data)
        except json.JSONDecodeError:
            return None

        return {
            "message": data.get("message", ""),
            "sender": data.get("sender", "Unknown"),
            "timestamp": data.get("timestamp", commit.commit_time),
            "commit_sha": str(commit.id),
        }


# Global instance for easy access
_chat_repo: Optional[GitChatRepository] = None


def get_chat_repository() -> GitChatRepository:
    """Get or create the global chat repository instance."""
    global _chat_repo
    if _chat_repo is None:
        # Check if repository exists before creating
        repo_path = Path(".hyphae_chat")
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
    message: str, sender: str = "Unknown Sender", branch: str = "main"
) -> str:
    """Add a chat message to the repository.

    Args:
        message: The chat message
        sender: Who sent the message
        branch: Branch to commit to

    Returns:
        Commit SHA
    """
    repo = get_chat_repository()
    commit_sha = repo.add_message(message, sender, branch)
    push_if_remote_exists()
    return commit_sha


def get_chat_messages(
    branch: Optional[str] = None, limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Get chat messages from the repository.

    Args:
        branch: Branch to read from (if None, uses current branch)
        limit: Maximum number of messages

    Returns:
        List of chat messages
    """
    repo = get_chat_repository()
    return repo.get_messages(branch, limit)


def push_if_remote_exists() -> None:
    """Pushes changes to the remote if one is configured."""
    repo = get_chat_repository()
    if repo.has_remote():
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
    else:
        logging.info("No remote configured. Skipping push.")
