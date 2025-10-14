"""Git integration module for Hyphae chat system using pygit2."""

import os
import json
import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
import pygit2


class GitChatRepository:
    """Git repository manager for chat messages using empty commits."""
    
    def __init__(self, repo_path: str = ".hyphae_chat"):
        """Initialize the git chat repository.
        
        Args:
            repo_path: Path to the git repository
        """
        self.repo_path = Path(repo_path)
        self.repo: Optional[pygit2.Repository] = None
        self._initialize_repository()
    
    def _initialize_repository(self) -> None:
        """Initialize or open the git repository."""
        if not self.repo_path.exists():
            # Create directory if it doesn't exist
            self.repo_path.mkdir(parents=True, exist_ok=True)
            
            # Initialize new repository
            self.repo = pygit2.init_repository(str(self.repo_path), bare=False)
            
            # Create initial commit
            self._create_initial_commit()
        else:
            # Open existing repository
            try:
                self.repo = pygit2.Repository(str(self.repo_path))
            except pygit2.GitError:
                # Repository exists but is corrupted, reinitialize
                self.repo = pygit2.init_repository(str(self.repo_path), bare=False)
                self._create_initial_commit()
    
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
    
    def _ensure_branch(self, branch: str) -> None:
        """Ensure the specified branch exists."""
        if not self.repo:
            return
            
        try:
            self.repo.lookup_reference(f"refs/heads/{branch}")
        except KeyError:
            # Branch doesn't exist, create it from current HEAD
            head_ref = self.repo.head
            commit = self.repo[head_ref.target]
            self.repo.create_branch(branch, commit)
    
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
    
    def create_chat_branch(self, branch_name: str, from_branch: str = None) -> bool:
        """Create a new chat branch.
        
        Args:
            branch_name: Name of the new branch
            from_branch: Branch to create from (if None, uses current branch)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.repo:
            return False
        
        try:
            # If from_branch is specified, use it; otherwise use current HEAD
            if from_branch:
                try:
                    source_ref = self.repo.lookup_reference(f"refs/heads/{from_branch}")
                    commit = self.repo[source_ref.target]
                except KeyError:
                    # Branch doesn't exist, use current HEAD
                    commit = self.repo[self.repo.head.target]
            else:
                # Use current HEAD
                commit = self.repo[self.repo.head.target]
            
            self.repo.create_branch(branch_name, commit)
            return True
        except (KeyError, pygit2.GitError):
            return False
    
    def list_branches(self) -> List[str]:
        """List all branches in the repository."""
        if not self.repo:
            return []
        
        branches = []
        for ref in self.repo.listall_references():
            if ref.startswith("refs/heads/"):
                branches.append(ref[11:])  # Remove "refs/heads/" prefix
        return branches
    
    def switch_branch(self, branch: str) -> bool:
        """Switch to a different branch.
        
        Args:
            branch: Branch name to switch to
            
        Returns:
            True if successful, False otherwise
        """
        if not self.repo:
            return False
        
        try:
            branch_ref = self.repo.lookup_reference(f"refs/heads/{branch}")
            self.repo.checkout(branch_ref)
            return True
        except (KeyError, pygit2.GitError):
            return False

    def has_remote(self) -> bool:
        """Check if the repository has any remotes configured."""
        if not self.repo:
            return False
        return bool(list(self.repo.remotes))

    def push_changes(self, remote_name: str = "origin", branch: str = None) -> bool:
        """Push changes to the specified remote.

        Args:
            remote_name: Name of the remote to push to.
            branch: Branch to push (if None, uses current branch).

        Returns:
            True if push was successful, False otherwise.
        """
        if not self.repo:
            return False

        try:
            remote = self.repo.remotes[remote_name]
        except KeyError:
            # Remote not found
            return False

        if branch is None:
            try:
                branch = self.repo.head.shorthand
            except pygit2.GitError:
                # No HEAD, likely an empty repo, but we should have an initial commit
                return False

        # Credentials are required for pushing
        # pygit2 requires a callback for credentials, but we'll use None for now
        callbacks = pygit2.RemoteCallbacks()

        try:
            remote.push([f"refs/heads/{branch}"], callbacks=callbacks)
            return True
        except pygit2.GitError as e:
            print(f"Git push failed: {e}")
            return False



# Global instance for easy access
_chat_repo: Optional[GitChatRepository] = None


def get_chat_repository() -> GitChatRepository:
    """Get or create the global chat repository instance."""
    global _chat_repo
    if _chat_repo is None:
        _chat_repo = GitChatRepository()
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
        repo.push_changes()
    else:
        print("No remote configured. Skipping push.")