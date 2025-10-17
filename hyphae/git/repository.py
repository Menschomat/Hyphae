"""Generic Git utilities using pygit2."""

import logging
from pathlib import Path
from typing import List, Optional, cast

import pygit2

from .credentials import get_remote_callbacks
from .fetch import fetch_changes as fetch_changes_func
from .pull import get_remote_head_oid as get_remote_head_oid_func
from .pull import is_pull_needed as is_pull_needed_func
from .pull import pull_changes as pull_changes_func
from .push import push_changes as push_changes_func

# Constants
REFS_HEADS_PREFIX = "refs/heads/"
README_FILENAME = "README.md"
INITIAL_COMMIT_MESSAGE = "Initial commit: Hyphae repository setup"
SYSTEM_AUTHOR_NAME = "Hyphae System"
SYSTEM_AUTHOR_EMAIL = "system@hyphae"
DEFAULT_REMOTE_NAME = "origin"


class GitRepositoryError(Exception):
    """Custom exception for Git repository operations."""

    pass


class GitRepository:
    """Generic Git repository manager."""

    def __init__(self, repo_path: str, clone_url: Optional[str] = None):
        """Initialize the git repository.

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
            except pygit2.GitError as e:
                # Repository exists but is corrupted, reinitialize
                logging.warning(f"Repository corrupted, reinitializing: {e}")
                self.repo = pygit2.init_repository(
                    str(self.repo_path), bare=False
                )
                self._create_initial_commit()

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
            callbacks = get_remote_callbacks()
            self.repo = pygit2.clone_repository(
                clone_url, str(self.repo_path), callbacks=callbacks
            )
        except pygit2.GitError as e:
            raise GitRepositoryError(
                f"Failed to clone repository from {clone_url}: {e}"
            ) from e

    def _create_initial_commit(self) -> None:
        """Create initial commit for the repository."""
        if not self.repo:
            return

        # Create README file
        readme_path = self.repo_path / README_FILENAME
        readme_path.write_text(
            "# Hyphae Git Repository\n\n"
            "This is a generic Git repository managed by Hyphae.\n"
        )

        # Stage the README
        index = self.repo.index
        index.add(README_FILENAME)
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

    def _ensure_branch(self, branch: str) -> None:
        """Ensure the specified branch exists, creating an empty branch if it
        doesn't."""
        if not self.repo:
            return

        try:
            self.repo.lookup_reference(f"{REFS_HEADS_PREFIX}{branch}")
        except KeyError:
            # Branch doesn't exist, create an empty branch (orphan branch)
            self._create_orphan_branch(branch)

    def _create_orphan_branch(self, branch_name: str) -> None:
        """Create an orphan branch with an initial empty commit."""
        if not self.repo:
            return

        # Create a new initial commit for this branch
        builder = self.repo.TreeBuilder()
        tree = builder.write()

        author = pygit2.Signature(SYSTEM_AUTHOR_NAME, SYSTEM_AUTHOR_EMAIL)
        commit_oid = self.repo.create_commit(
            None,  # No reference, we'll set it manually
            author,
            author,
            f"Initial commit: {branch_name} branch",
            tree,
            [],  # No parents - this is an orphan branch
        )

        # Create the branch pointing to this new commit
        self.repo.create_branch(
            branch_name, cast(pygit2.Commit, self.repo[commit_oid])
        )

    def create_branch(
        self, branch_name: str, from_branch: Optional[str] = None
    ) -> bool:
        """Create a new branch.

        Args:
            branch_name: Name of the new branch
            from_branch: Branch to create from (if None, creates empty branch)

        Returns:
            True if successful, False otherwise

        Raises:
            GitRepositoryError: If branch creation fails
        """
        logging.debug(
            f"Creating branch '{branch_name}' from '{from_branch}'. "
            f"Repo initialized: {self.repo is not None}"
        )
        if not self.repo:
            return False

        try:
            if from_branch:
                commit = self._get_commit_from_branch(from_branch)
                self.repo.create_branch(
                    branch_name, cast(pygit2.Commit, commit)
                )
            else:
                # Create empty branch (orphan branch)
                self._create_orphan_branch(branch_name)

            return True
        except (KeyError, pygit2.GitError) as e:
            logging.error(f"Failed to create branch '{branch_name}': {e}")
            raise GitRepositoryError(f"Failed to create branch: {e}") from e

    def _get_commit_from_branch(self, branch_name: str) -> pygit2.Commit:
        """Get the commit object for a branch, falling back to HEAD if not
        found."""
        if not self.repo:
            raise GitRepositoryError("Repository not initialized")

        try:
            source_ref = self.repo.lookup_reference(
                f"{REFS_HEADS_PREFIX}{branch_name}"
            )
            return cast(pygit2.Commit, self.repo[source_ref.target])
        except KeyError:
            # Branch doesn't exist, use current HEAD
            return cast(pygit2.Commit, self.repo[self.repo.head.target])

    def list_branches(self) -> List[str]:
        """List all branches in the repository."""
        if not self.repo:
            return []

        prefix_len = len(REFS_HEADS_PREFIX)
        return [
            ref[prefix_len:]
            for ref in self.repo.listall_references()
            if ref.startswith(REFS_HEADS_PREFIX)
        ]

    def branch_exists(self, branch_name: str) -> bool:
        """Check if a branch with the given name exists."""
        if not self.repo:
            return False
        try:
            self.repo.lookup_reference(f"{REFS_HEADS_PREFIX}{branch_name}")
            return True
        except KeyError:
            return False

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
            branch_ref = self.repo.lookup_reference(
                f"{REFS_HEADS_PREFIX}{branch}"
            )
            self.repo.checkout(branch_ref)
            return True
        except (KeyError, pygit2.GitError) as e:
            logging.warning(f"Failed to switch to branch '{branch}': {e}")
            return False

    def fetch_changes(self, remote_name: str = DEFAULT_REMOTE_NAME) -> bool:
        """Fetch changes from the specified remote."""
        if not self.repo:
            return False
        return fetch_changes_func(self.repo, remote_name)

    def pull_changes(
        self,
        remote_name: str = DEFAULT_REMOTE_NAME,
        branch: Optional[str] = None,
    ) -> bool:
        """Pull changes from the specified remote and merge."""
        if not self.repo:
            return False
        return pull_changes_func(self.repo, remote_name, branch)

    def is_pull_needed(
        self,
        remote_name: str = DEFAULT_REMOTE_NAME,
        branch: Optional[str] = None,
    ) -> bool:
        """Check if a pull is needed by comparing local and remote heads."""
        if not self.repo:
            return False
        return is_pull_needed_func(self.repo, remote_name, branch)

    def get_remote_head_oid(
        self,
        remote_name: str = DEFAULT_REMOTE_NAME,
        branch: Optional[str] = None,
    ) -> Optional[pygit2.Oid]:
        """Get the OID of the remote head for the current branch."""
        if not self.repo:
            return None
        return get_remote_head_oid_func(self.repo, remote_name, branch)

    def has_remote(self) -> bool:
        """Check if the repository has any remotes configured."""
        if not self.repo:
            return False
        return bool(list(self.repo.remotes))

    def push_changes(
        self,
        remote_name: str = DEFAULT_REMOTE_NAME,
        branch: Optional[str] = None,
    ) -> bool:
        """Push changes to the specified remote."""
        if not self.repo:
            return False
        return push_changes_func(self.repo, remote_name, branch)
