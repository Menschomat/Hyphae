"""Git pull operation."""

import logging
from typing import Optional

import pygit2

from .fetch import fetch_changes


def pull_changes(
    repo: pygit2.Repository,
    remote_name: str = "origin",
    branch: Optional[str] = None,
) -> bool:
    """Pull changes from the specified remote and merge."""
    logging.info("Pulling changes")
    if not repo:
        return False

    if branch is None:
        try:
            branch = repo.head.shorthand
        except pygit2.GitError:
            return False

    # 1. Fetch changes
    if not fetch_changes(repo, remote_name):
        return False

    # 2. Get remote tracking branch
    remote_branch_name = f"refs/remotes/{remote_name}/{branch}"
    try:
        remote_branch_ref = repo.lookup_reference(remote_branch_name)
    except KeyError:
        logging.warning(
            f"Remote tracking branch {remote_branch_name} not found."
        )
        return False

    # 3. Get local branch
    try:
        local_branch_ref = repo.lookup_reference(f"refs/heads/{branch}")
    except KeyError:
        logging.error(f"Local branch refs/heads/{branch} not found.")
        return False

    # Check if merge is needed
    if local_branch_ref.target == remote_branch_ref.target:
        logging.info("No changes - already up to date")
        return True

    # 4. Perform merge analysis
    merge_result, _ = repo.merge_analysis(remote_branch_ref.target)
    logging.info(f"Merge analysis result: {merge_result}")

    try:
        if merge_result & pygit2.GIT_MERGE_ANALYSIS_UP_TO_DATE:
            logging.info("Repository is already up to date")
            return True

        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_FASTFORWARD:
            logging.info("Performing fast-forward merge")
            # Update the local branch reference to point to remote
            local_branch_ref.set_target(remote_branch_ref.target)
            # Update working directory
            repo.checkout_tree(repo.get(remote_branch_ref.target))
            # Update HEAD if we're on this branch
            if repo.head.name == local_branch_ref.name:
                repo.head.set_target(remote_branch_ref.target)
            return True

        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_NORMAL:
            logging.info("Performing normal (3-way) merge")
            # Perform the merge
            repo.merge(remote_branch_ref.target)

            # Check for conflicts
            if repo.index.conflicts is not None:
                logging.error(
                    "Merge conflicts detected - manual resolution required"
                )
                # Clean up merge state
                repo.state_cleanup()
                return False

            # Create merge commit
            tree = repo.index.write_tree()
            author = pygit2.Signature("Hyphae System", "system@hyphae")
            committer = author

            # Create the merge commit
            merge_commit = repo.create_commit(
                local_branch_ref.name,  # Reference to update
                author,
                committer,
                (
                    f"Merge remote-tracking branch '{remote_name}/{branch}' "
                    f"into {branch}"
                ),
                tree,
                [
                    local_branch_ref.target,
                    remote_branch_ref.target,
                ],  # Parents
            )

            # Clean up merge state
            repo.state_cleanup()

            # Update working directory
            repo.checkout_tree(repo.get(merge_commit))

            logging.info("Normal merge completed successfully")
            return True

        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_UNBORN:
            logging.error("Cannot merge - local branch is unborn")
            return False

        elif merge_result & pygit2.GIT_MERGE_ANALYSIS_NONE:
            logging.info("No merge necessary")
            return True

        else:
            logging.error(f"Unhandled merge analysis result: {merge_result}")
            return False

    except pygit2.GitError as e:
        logging.error(f"Git error during merge: {e}")
        # Try to clean up any partial merge state
        try:
            if repo.index.conflicts is not None:
                repo.state_cleanup()
        except Exception:
            pass
        return False

    except Exception as e:
        logging.error(f"Unexpected error during merge: {e}")
        return False


def is_pull_needed(
    repo: pygit2.Repository,
    remote_name: str = "origin",
    branch: Optional[str] = None,
) -> bool:
    """Check if a pull is needed by comparing local and remote heads."""
    if not repo:
        return False

    if branch is None:
        try:
            branch = repo.head.shorthand
        except pygit2.GitError:
            return False

    # Ensure we have the latest remote info
    if not fetch_changes(repo, remote_name):
        return False

    try:
        local_head_oid = repo.head.target
    except pygit2.GitError:
        # No HEAD, likely an empty repo
        return False

    remote_head_oid = get_remote_head_oid(repo, remote_name, branch)

    if remote_head_oid is None:
        return False  # No remote tracking branch found

    return local_head_oid != remote_head_oid


def get_remote_head_oid(
    repo: pygit2.Repository,
    remote_name: str = "origin",
    branch: Optional[str] = None,
) -> Optional[pygit2.Oid]:
    """Get the OID of the remote head for the current branch."""
    if not repo:
        return None

    if branch is None:
        try:
            branch = repo.head.shorthand
        except pygit2.GitError:
            return None
    remote_branch_name = f"refs/remotes/{remote_name}/{branch}"
    try:
        remote_branch_ref = repo.lookup_reference(remote_branch_name)
        return remote_branch_ref.target  # type: ignore[return-value]
    except KeyError:
        return None
