"""Tests for git integration functionality."""

import tempfile
import shutil
import pytest
from pathlib import Path

from hyphae.git_integration import GitChatRepository


class TestGitChatRepository:
    """Test suite for GitChatRepository."""
    
    def setup_method(self):
        """Set up a temporary directory for each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = Path(self.temp_dir) / "test_chat_repo"
    
    def teardown_method(self):
        """Clean up temporary directory after each test."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_repository_initialization(self):
        """Test that repository is properly initialized."""
        repo = GitChatRepository(str(self.repo_path))
        
        assert repo.repo is not None
        assert self.repo_path.exists()
        assert (self.repo_path / ".git").exists()
        assert (self.repo_path / "README.md").exists()
        
        # Verify initial commit exists
        commits = list(repo.repo.walk(repo.repo.head.target))
        assert len(commits) >= 1
        assert "Initial commit" in commits[0].message
    
    def test_add_message(self):
        """Test adding a chat message as empty commit."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Add a test message
        commit_sha = repo.add_message("Hello, world!", "TestUser")
        
        assert commit_sha is not None
        assert len(commit_sha) == 40  # SHA-1 hash length
        
        # Verify the commit exists
        commit = repo.repo[commit_sha]
        assert commit is not None
        assert 'Chat: {"sender": "TestUser"' in commit.message
        assert "Hello, world!" in commit.message
    
    def test_get_messages(self):
        """Test retrieving messages from repository."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Add multiple messages
        repo.add_message("First message", "User1")
        repo.add_message("Second message", "User2")
        
        # Retrieve messages
        messages = repo.get_messages()
        
        assert len(messages) == 2
        
        # Check message order (should be chronological)
        assert messages[0]["sender"] == "User1"
        assert messages[0]["message"] == "First message"
        assert messages[1]["sender"] == "User2"
        assert messages[1]["message"] == "Second message"
        
        # Check that commit SHA is included
        assert "commit_sha" in messages[0]
        assert len(messages[0]["commit_sha"]) == 40
    
    def test_create_chat_branch(self):
        """Test creating new chat branches."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Add a message to current branch
        repo.add_message("Main branch message", "User1")
        
        # Get the current branch name
        current_branch = repo.repo.head.shorthand
        
        # Create a new branch
        result = repo.create_chat_branch("new-chat", current_branch)
        assert result is True
        
        # Verify branch exists
        branches = repo.list_branches()
        assert "new-chat" in branches
        
        # Switch to new branch and add message
        repo.switch_branch("new-chat")
        repo.add_message("New branch message", "User2")
        
        # Verify messages are branch-specific
        original_branch_messages = repo.get_messages(current_branch)
        new_branch_messages = repo.get_messages("new-chat")
        
        # Original branch should only have the original message
        assert len(original_branch_messages) == 1
        assert original_branch_messages[0]["message"] == "Main branch message"
        
        # New branch should have both messages (inherits from original branch)
        assert len(new_branch_messages) == 2
        assert new_branch_messages[0]["message"] == "Main branch message"
        assert new_branch_messages[1]["message"] == "New branch message"
    
    def test_list_branches(self):
        """Test listing available branches."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Create multiple branches
        repo.create_chat_branch("branch1")
        repo.create_chat_branch("branch2")
        
        branches = repo.list_branches()
        
        # Should include initial branch (master) and created branches
        assert "master" in branches
        assert "branch1" in branches
        assert "branch2" in branches
    
    def test_switch_branch(self):
        """Test switching between branches."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Create a new branch
        repo.create_chat_branch("test-branch")
        
        # Switch to the new branch
        result = repo.switch_branch("test-branch")
        assert result is True
        
        # Verify we're on the correct branch
        current_branch = repo.repo.head.shorthand
        assert current_branch == "test-branch"
    
    def test_message_parsing(self):
        """Test parsing commit messages into chat data."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Add a message with special characters
        test_message = "Hello, world!\nThis is a multi-line message.\nWith special chars: !@#$%^&*()"
        commit_sha = repo.add_message(test_message, "TestUser")
        
        # Retrieve and parse the message
        messages = repo.get_messages()
        assert len(messages) == 1
        
        message_data = messages[0]
        assert message_data["sender"] == "TestUser"
        assert message_data["message"] == test_message
        assert "commit_sha" in message_data
        assert message_data["commit_sha"] == commit_sha
    
    def test_empty_repository_messages(self):
        """Test getting messages from empty repository."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Should return empty list (excluding initial commit)
        messages = repo.get_messages()
        assert messages == []
    
    def test_message_limit(self):
        """Test limiting the number of retrieved messages."""
        repo = GitChatRepository(str(self.repo_path))
        
        # Add multiple messages
        for i in range(5):
            repo.add_message(f"Message {i}", f"User{i}")
        
        # Test with limit
        messages = repo.get_messages(limit=3)
        assert len(messages) == 3
        
        # Messages should be in chronological order (oldest first)
        # Git walker gives newest first, so we reverse to get chronological
        assert messages[0]["sender"] == "User0"
        assert messages[1]["sender"] == "User1"
        assert messages[2]["sender"] == "User2"


def test_global_functions():
    """Test the global convenience functions."""
    with tempfile.TemporaryDirectory() as temp_dir:
        import hyphae.git_integration as gi
        
        # Temporarily override the global repo path
        original_repo = gi._chat_repo
        gi._chat_repo = GitChatRepository(str(Path(temp_dir) / "global_test"))
        
        try:
            # Test adding a message
            commit_sha = gi.add_chat_message("Global test message", "GlobalUser")
            assert commit_sha is not None
            
            # Test retrieving messages
            messages = gi.get_chat_messages()
            assert len(messages) == 1
            assert messages[0]["sender"] == "GlobalUser"
            assert messages[0]["message"] == "Global test message"
            
        finally:
            # Restore original repo
            gi._chat_repo = original_repo