"""Generic Git utilities using pygit2."""

import logging
from pathlib import Path
from typing import Callable, List, Optional

import pygit2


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
            callbacks = pygit2.RemoteCallbacks(
                credentials=self._get_credentials_callback()
            )
            self.repo = pygit2.clone_repository(
                clone_url, str(self.repo_path), callbacks=callbacks
            )
        except pygit2.GitError as e:
            raise RuntimeError(
                f"Failed to clone repository from {clone_url}: {e}"
            ) from e

    def _get_credentials_callback(
        self,
    ) -> Callable[
        [str, Optional[str], int], Optional[pygit2.Keypair | pygit2.UserPass]
    ]:
        """Get credentials callback for pygit2 operations."""

        def credentials_callback(
            url: str, username_from_url: Optional[str], allowed_types: int
        ) -> Optional[pygit2.Keypair | pygit2.UserPass]:
            # Try SSH key first
            if allowed_types & pygit2.GIT_CREDENTIAL_SSH_KEY:
                try:
                    return pygit2.Keypair(
                        "git", "~/.ssh/id_rsa.pub", "~/.ssh/id_rsa", ""
                    )
                except (OSError, pygit2.GitError):
                    pass

            # Try username/password from git credential helper
            if allowed_types & pygit2.GIT_CREDENTIAL_USERPASS_PLAINTEXT:
                creds = self._get_git_credentials(url)
                if creds:
                    username = creds.get("username", username_from_url)
                    password = creds.get("password", "")
                    if username and password:
                        return pygit2.UserPass(username, password)

            return None

        return credentials_callback

    def _get_git_credentials(self, url: str) -> Optional[dict[str, str]]:
        """Get credentials from git credential helper."""
        import subprocess

        try:
            process = subprocess.Popen(
                ["git", "credential", "fill"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            input_data = f"url={url}\n\n"
            stdout, stderr = process.communicate(input=input_data)

            if process.returncode == 0:
                credentials = {}
                for line in stdout.strip().split("\n"):
                    if "=" in line:
                        key, value = line.split("=", 1)
                        credentials[key] = value
                return credentials

        except Exception as e:
            logging.error(f"Error getting credentials: {e}")

        return None

    def _create_initial_commit(self) -> None:
        """Create initial commit for the repository."""
        if not self.repo:
            return

        # Create README file
        readme_path = self.repo_path / "README.md"
        readme_path.write_text(
            "# Hyphae Git Repository\n\nThis is a generic Git repository managed by Hyphae.\n"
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
        """Ensure the specified branch exists, creating an empty branch if it doesn't."""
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
            self.repo.create_branch(branch, self.repo[commit_oid])

    def create_branch(self, branch_name: str, from_branch: str = None) -> bool:
        """Create a new branch.

        Args:
            branch_name: Name of the new branch
            from_branch: Branch to create from (if None, creates empty branch)

        Returns:
            True if successful, False otherwise
        """
        logging.debug(
            f"GitUtils: Attempting to create branch '{branch_name}' from '{from_branch}'. Repo initialized: {self.repo is not None}"
        )
        if not self.repo:
            return False

        try:
            # If from_branch is specified, use it; otherwise create empty branch
            if from_branch:
                try:
                    source_ref = self.repo.lookup_reference(
                        f"refs/heads/{from_branch}"
                    )
                    commit = self.repo[source_ref.target]
                except KeyError:
                    # Branch doesn't exist, use current HEAD
                    commit = self.repo[self.repo.head.target]
                self.repo.create_branch(branch_name, commit)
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
                self.repo.create_branch(branch_name, self.repo[commit_oid])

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

        try:
            remote = self.repo.remotes[remote_name]
        except KeyError:
            return False

        callbacks = pygit2.RemoteCallbacks()
        try:
            remote.fetch(callbacks=callbacks)
            return True
        except pygit2.GitError as e:
            print(f"Git fetch failed: {e}")
            return False

    def pull_changes(
        self, remote_name: str = "origin", branch: str = None
    ) -> bool:
        """Pull changes from the specified remote and merge."""
        if not self.repo:
            return False

        if branch is None:
            try:
                branch = self.repo.head.shorthand
            except pygit2.GitError:
                return False

        # 1. Fetch changes
        if not self.fetch_changes(remote_name):
            return False

        # 2. Get remote tracking branch
        remote_branch_name = f"refs/remotes/{remote_name}/{branch}"
        try:
            remote_branch_ref = self.repo.lookup_reference(remote_branch_name)
        except KeyError:
            print(f"Remote tracking branch {remote_branch_name} not found.")
            return False

        # 3. Get local branch
        local_branch_ref = self.repo.lookup_reference(f"refs/heads/{branch}")

        # Check if merge is needed (if local head is different from remote head)
        if local_branch_ref.target == remote_branch_ref.target:
            return True  # Already up to date

        # 4. Merge
        # pygit2.Repository.merge returns a tuple (merge_result, merge_head_oid)
        # merge_result is a pygit2.MergeAnalysis
        merge_result, _ = self.repo.merge(remote_branch_ref.target)

        if merge_result & pygit2.GIT_MERGE_ANALYSIS_FASTFORWARD:
            # Fast-forward merge
            self.repo.checkout(local_branch_ref)
            return True
        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_UP_TO_DATE:
            return True  # Already up to date (should have been caught earlier, but safe to check)
        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_NONE:
            # No merge needed (should have been caught earlier)
            return True
        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_NORMAL:
            # Recursive merge (3-way merge)

            # Get the index after merge
            index = self.repo.index

            # Create the merge commit
            author = pygit2.Signature("Hyphae System", "system@hyphae")
            tree = index.write_tree()

            # Parents are local head and remote head
            parents = [local_branch_ref.target, remote_branch_ref.target]

            self.repo.create_commit(
                local_branch_ref.name,
                author,
                author,
                f"Merge remote-tracking branch '{remote_branch_name}' into {branch}",
                tree,
                parents,
            )

            # Update HEAD
            self.repo.checkout(local_branch_ref)
            return True
        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_UNBORN:
            # Unborn branch
            return False
        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_NORMAL:
            # Forced merge
            return False
        else:
            # Conflict or other issue
            print(f"Merge failed with analysis result: {merge_result}")
            return False

    def is_pull_needed(
        self, remote_name: str = "origin", branch: str = None
    ) -> bool:
        """Check if a pull is needed by comparing local and remote heads."""
        if not self.repo:
            return False

        if branch is None:
            try:
                branch = self.repo.head.shorthand
            except pygit2.GitError:
                return False

        # Ensure we have the latest remote info
        if not self.fetch_changes(remote_name):
            return False

        try:
            local_head_oid = self.repo.head.target
        except pygit2.GitError:
            # No HEAD, likely an empty repo
            return False

        remote_head_oid = self.get_remote_head_oid(remote_name, branch)

        if remote_head_oid is None:
            return False  # No remote tracking branch found

        return local_head_oid != remote_head_oid

    def get_remote_head_oid(
        self, remote_name: str = "origin", branch: str = None
    ) -> Optional[pygit2.Oid]:
        """Get the OID of the remote head for the current branch."""
        if not self.repo:
            return None

        if branch is None:
            try:
                branch = self.repo.head.shorthand
            except pygit2.GitError:
                return None

        remote_branch_name = f"refs/remotes/{remote_name}/{branch}"
        try:
            remote_branch_ref = self.repo.lookup_reference(remote_branch_name)
            return remote_branch_ref.target
        except KeyError:
            return None

    def has_remote(self) -> bool:
        """Check if the repository has any remotes configured."""
        if not self.repo:
            return False
        return bool(list(self.repo.remotes))

    def push_changes(
        self, remote_name: str = "origin", branch: str = None
    ) -> bool:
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
                # No HEAD
                return False

        # Use system git for authentication (fallback to pygit2 if needed)
        import os
        import subprocess

        try:
            # Change to repo directory and use git push
            original_cwd = os.getcwd()
            os.chdir(str(self.repo_path))

            result = subprocess.run(
                ["git", "push", remote_name, branch],
                capture_output=True,
                text=True,
                timeout=30,
            )

            os.chdir(original_cwd)

            if result.returncode == 0:
                return True
            else:
                print(f"Git push failed: {result.stderr.strip()}")
                return False

        except subprocess.TimeoutExpired:
            print("Git push timed out")
            return False
        except Exception as e:
            print(f"Git push failed with exception: {e}")
            return False
