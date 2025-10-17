"""Git credentials handling utilities."""

import logging
from typing import Callable, Optional

import pygit2


def _credentials_callback(
    url: str, username_from_url: Optional[str], allowed_types: int
) -> Optional[pygit2.Keypair | pygit2.UserPass]:
    # Try SSH agent first
    if allowed_types & pygit2.GIT_CREDENTIAL_SSH_KEY:
        try:
            return pygit2.KeypairFromAgent("git")
        except (OSError, pygit2.GitError):
            pass

        # Fallback to SSH key file
        try:
            return pygit2.Keypair(
                "git", "~/.ssh/id_rsa.pub", "~/.ssh/id_rsa", ""
            )
        except (OSError, pygit2.GitError):
            pass

    # Try username/password from git credential helper
    if allowed_types & pygit2.GIT_CREDENTIAL_USERPASS_PLAINTEXT:
        creds = get_git_credentials(url)
        if creds:
            username = creds.get("username", username_from_url)
            password = creds.get("password", "")
            if username and password:
                return pygit2.UserPass(username, password)

    return None


def get_credentials_callback() -> (
    Callable[
        [str, Optional[str], int], Optional[pygit2.Keypair | pygit2.UserPass]
    ]
):
    """Get credentials callback for pygit2 operations."""
    return _credentials_callback


def get_remote_callbacks() -> pygit2.RemoteCallbacks:
    """Get a RemoteCallbacks object with the global credentials callback."""
    callbacks = pygit2.RemoteCallbacks(
        credentials=get_credentials_callback(),  # type: ignore[arg-type]
    )
    return callbacks


def get_git_credentials(url: str) -> Optional[dict[str, str]]:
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
