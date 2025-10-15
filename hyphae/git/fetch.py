"""Git fetch operation."""

import logging

import pygit2

from .credentials import get_remote_callbacks


def fetch_changes(
    repo: pygit2.Repository, remote_name: str = "origin"
) -> bool:
    """Fetch changes from the specified remote."""
    if not repo:
        return False

    try:
        remote = repo.remotes[remote_name]
    except KeyError:
        return False

    callbacks = get_remote_callbacks()
    try:
        remote.fetch(callbacks=callbacks)
        return True
    except pygit2.GitError as e:
        logging.error(f"Git fetch failed: {e}")
        return False
