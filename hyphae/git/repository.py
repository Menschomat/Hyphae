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
            except pygit2.GitError:
                # Repository exists but is corrupted, reinitialize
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
            raise RuntimeError(
                f"Failed to clone repository from {clone_url}: {e}"
            ) from e

    def _create_initial_commit(self) -> None:
        """Create initial commit for the repository."""
        if not self.repo:
            return

        # Create README file
        readme_path = self.repo_path / "README.md"
        readme_path.write_text(
            "# Hyphae Git Repository\n\n"
            "This is a generic Git repository managed by Hyphae.\n"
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
            "Initial commit: Hyphae repository setup",
            tree,
            [],
        )

    def _ensure_branch(self, branch: str) -> None:
        """Ensure the specified branch exists, creating an empty branch if it
        doesn't."""
        if not self.repo:
            return

        try:
            self.repo.lookup_reference(f"refs/heads/{branch}")
        except KeyError:
            # Branch doesn't exist, create an empty branch (orphan branch)
            # Create a new initial commit for this branch
            builder = self.repo.TreeBuilder()
            tree = builder.write()

            author = pygit2.Signature("Hyphae System", "system@hyphae")
            commit_oid = self.repo.create_commit(
                None,  # No reference, we'll set it manually
                author,
                author,
                f"Initial commit: {branch} branch",
                tree,
                [],  # No parents - this is an orphan branch
            )

            # Create the branch pointing to this new commit
            self.repo.create_branch(
                branch, cast(pygit2.Commit, self.repo[commit_oid])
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
        """
        logging.debug(
            f"GitUtils: Attempting to create branch '{branch_name}' "
            f"from '{from_branch}'. Repo initialized: {self.repo is not None}"
        )
        if not self.repo:
            return False

        try:
            # If from_branch is specified, use it; otherwise create empty
            # branch
            if from_branch:
                try:
                    source_ref = self.repo.lookup_reference(
                        f"refs/heads/{from_branch}"
                    )
                    commit = self.repo[source_ref.target]
                except KeyError:
                    # Branch doesn't exist, use current HEAD
                    commit = self.repo[self.repo.head.target]
                self.repo.create_branch(
                    branch_name, cast(pygit2.Commit, commit)
                )
            else:
                # Create empty branch (orphan branch)
                builder = self.repo.TreeBuilder()
                tree = builder.write()

                author = pygit2.Signature("Hyphae System", "system@hyphae")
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

            return True
        except (KeyError, pygit2.GitError) as e:
            logging.error(f"Git error creating branch '{branch_name}': {e}")
            raise RuntimeError(f"Git error creating branch: {e}") from e

    def list_branches(self) -> List[str]:
        """List all branches in the repository."""
        if not self.repo:
            return []

        branches = []
        for ref in self.repo.listall_references():
            if ref.startswith("refs/heads/"):
                branches.append(ref[11:])  # Remove "refs/heads/" prefix
        return branches

    def branch_exists(self, branch_name: str) -> bool:
        """Check if a branch with the given name exists."""
        if not self.repo:
            return False
        try:
            self.repo.lookup_reference(f"refs/heads/{branch_name}")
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
            branch_ref = self.repo.lookup_reference(f"refs/heads/{branch}")
            self.repo.checkout(branch_ref)
            return True
        except (KeyError, pygit2.GitError):
            return False

    def fetch_changes(self, remote_name: str = "origin") -> bool:
        """Fetch changes from the specified remote."""
        if not self.repo:
            return False
        return fetch_changes_func(self.repo, remote_name)

    def pull_changes(
        self, remote_name: str = "origin", branch: Optional[str] = None
    ) -> bool:
        """Pull changes from the specified remote and merge."""
        if not self.repo:
            return False
        return pull_changes_func(self.repo, remote_name, branch)

    def is_pull_needed(
        self, remote_name: str = "origin", branch: Optional[str] = None
    ) -> bool:
        """Check if a pull is needed by comparing local and remote heads."""
        if not self.repo:
            return False
        return is_pull_needed_func(self.repo, remote_name, branch)

    def get_remote_head_oid(
        self, remote_name: str = "origin", branch: Optional[str] = None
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
        self, remote_name: str = "origin", branch: Optional[str] = None
    ) -> bool:
        """Push changes to the specified remote."""
        if not self.repo:
            return False
        return push_changes_func(self.repo, remote_name, branch)
