"""Git integration module for Hyphae chat system using pygit2."""

import os
import json
import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
import pygit2

from .git_utils import GitRepository


class GitChatRepository(GitRepository):
    """Git repository manager for chat messages using empty commits."""

    def __init__(self, repo_path: str = ".hyphae_chat", clone_url: str = None):
        """Initialize the git chat repository.

        Args:
            repo_path: Path to the git repository
            clone_url: URL to clone from (if None, creates local repo)
        """
        self.repo_path = Path(repo_path)
        self.repo: Optional[pygit2.Repository] = None
        if clone_url:
            self._clone_repository(clone_url)
        else:
            self._initialize_repository()

    def _clone_repository(self, clone_url: str) -> None:
        """Clone a repository from the given URL."""
        if self.repo_path.exists():
            # If directory exists, try to open it as a repository
            try:
                self.repo = pygit2.Repository(str(self.repo_path))
                return
            except pygit2.GitError:
                # Directory exists but not a valid repo, remove it
                import shutil
                shutil.rmtree(str(self.repo_path))

        # Create parent directory if it doesn't exist
        self.repo_path.parent.mkdir(parents=True, exist_ok=True)

        # Clone the repository with authentication callbacks
        try:
            callbacks = pygit2.RemoteCallbacks(credentials=self._get_credentials_callback())
            self.repo = pygit2.clone_repository(clone_url, str(self.repo_path), callbacks=callbacks)
        except pygit2.GitError as e:
            raise RuntimeError(f"Failed to clone repository from {clone_url}: {e}") from e

    def _get_credentials_callback(self):
        """Get credentials callback for pygit2 operations."""
        def credentials_callback(url, username_from_url, allowed_types):
            # Try SSH key first
            if allowed_types & pygit2.GIT_CREDENTIAL_SSH_KEY:
                try:
                    return pygit2.Keypair("git", "~/.ssh/id_rsa.pub", "~/.ssh/id_rsa", "")
                except:
                    pass

            # Try username/password from git credential helper
            if allowed_types & pygit2.GIT_CREDENTIAL_USERPASS_PLAINTEXT:
                creds = self._get_git_credentials(url)
                if creds:
                    username = creds.get('username', username_from_url)
                    password = creds.get('password', '')
                    if username and password:
                        return pygit2.UserPass(username, password)

            return None

        return credentials_callback

    def _get_git_credentials(self, url):
        """Get credentials from git credential helper."""
        import subprocess

        try:
            process = subprocess.Popen([
                'git', 'credential', 'fill'
            ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            input_data = f"url={url}\n\n"
            stdout, stderr = process.communicate(input=input_data)

            if process.returncode == 0:
                credentials = {}
                for line in stdout.strip().split('\n'):
                    if '=' in line:
                        key, value = line.split('=', 1)
                        credentials[key] = value
                return credentials

        except Exception as e:
            print(f"Error getting credentials: {e}")

        return None
    
    def _create_initial_commit(self) -> None:
        """Create initial commit for the repository."""
        if not self.repo:
            return
            
        # Create README file
        readme_path = self.repo_path / "README.md"
        readme_path.write_text("# Hyphae Chat Repository\n\nThis repository stores chat messages as Git commits.\n")
        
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
            []
        )
    
    def add_message(self, message: str, sender: str = "You", branch: str = None) -> str:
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
        commit_message = self._format_commit_message(message, sender, timestamp)
        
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
            parent
        )
        
        return str(commit_oid)
    
    
    def _format_commit_message(self, message: str, sender: str, timestamp: str) -> str:
        """Format the commit message with chat metadata using JSON."""
        data = {
            "sender": sender,
            "message": message,
            "timestamp": timestamp
        }
        return f"Chat: {json.dumps(data)}"
    
    def get_messages(self, branch: str = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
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
        
        messages = []
        # Collect all commits first
        walker = self.repo.walk(branch_ref.target, pygit2.GIT_SORT_TIME)
        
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
    
    def _parse_commit_message(self, commit: pygit2.Commit) -> Optional[Dict[str, Any]]:
        """Parse commit message to extract chat data using JSON."""
        lines = commit.message.split('\n')
        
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
            "commit_sha": str(commit.id)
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


def create_chat_repository(clone_url: str = None) -> GitChatRepository:
    """Create a new chat repository instance, either cloned or local."""
    global _chat_repo
    _chat_repo = GitChatRepository(clone_url=clone_url)
    return _chat_repo


def add_chat_message(message: str, sender: str = "You", branch: str = "main") -> str:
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


def get_chat_messages(branch: str = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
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
        print("Remote found. Pushing changes...")
        success = repo.push_changes()
        if success:
            print("Push successful.")
        else:
            print("Push failed.")
    else:
        print("No remote configured. Skipping push.")