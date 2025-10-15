"""Git push operation."""

import logging
from typing import Optional

import pygit2

from .credentials import get_remote_callbacks


def push_changes(
    repo: pygit2.Repository,
    remote_name: str = "origin",
    branch: Optional[str] = None,
) -> bool:
    """Push changes to the specified remote.

    Args:
        repo: The pygit2 repository object.
        remote_name: Name of the remote to push to.
        branch: Branch to push (if None, uses current branch).

    Returns:
        True if push was successful, False otherwise.
    """
    if not repo:
        return False

    try:
        remote = repo.remotes[remote_name]
    except KeyError:
        # Remote not found
        return False

    if branch is None:
        try:
            branch = repo.head.shorthand
        except pygit2.GitError:
            # No HEAD
            return False

    # Use pygit2 push with credentials
    callbacks = get_remote_callbacks()

    try:
        # Push the branch to remote
        refspec = f"refs/heads/{branch}"
        remote.push([refspec], callbacks=callbacks)
        return True
    except pygit2.GitError as e:
        logging.error(f"Git push failed: {e}")
        return False
