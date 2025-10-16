"""Main module for the Hyphae project."""

import argparse
import logging
import os
import sys


# --- CA bundle handling (do this first!) ---
def _resource_path(name: str) -> str:
    # In cx_Freeze, the exe dir is sys.path[0]
    base = (
        sys.path[0]
        if getattr(sys, "frozen", False)
        else os.path.dirname(__file__)
    )
    return os.path.join(base, name)


# Prefer a bundled cacert.pem; fall back to certifi in dev
cacert_path = _resource_path("cacert.pem")
if not os.path.isfile(cacert_path):
    try:
        import certifi

        cacert_path = certifi.where()
    except Exception:
        cacert_path = ""

if cacert_path:
    os.environ["SSL_CERT_FILE"] = cacert_path  # OpenSSL standard
    os.environ["GIT_SSL_CAINFO"] = cacert_path  # Git/libgit2 common

# Now import pygit2 (it reads env during init)
import pygit2

# Be explicit as well (safe no-op if already correct)
try:
    import pygit2.settings

    if cacert_path:
        pygit2.settings.set_ssl_cert_locations(cacert_path, None)
except Exception as e:
    print(
        f"WARNING: Could not set pygit2 SSL cert locations: {e}",
        file=sys.stderr,
    )

from hyphae.app import run_app
from hyphae.utils import get_repo_path, setup_logging

setup_logging()


def main() -> int:
    """Main entry point for the application.

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    parser = argparse.ArgumentParser(
        description="Hyphae - Git-Based Chat System"
    )
    parser.add_argument(
        "--cli", action="store_true", help="Use command-line interface"
    )
    parser.add_argument(
        "--version", action="store_true", help="Show version information"
    )

    args = parser.parse_args()

    if args.version:
        logging.info(f"Hyphae version: {__import__('hyphae').__version__}")
        return 0

    if args.cli:
        # CLI mode (placeholder for future implementation)
        logging.info("CLI mode selected - feature coming soon!")
        logging.info("For now, please use --tui for the Textual interface")
        return 0

    # Default to TUI mode (if no other action was taken)
    repo_path = get_repo_path()
    logging.info(f"Analyzing repository at: {repo_path}")

    try:
        run_app()
        return 0
    except KeyboardInterrupt:
        logging.info("\nHyphae application terminated by user")
        return 0
    except Exception as e:
        logging.error(f"Error running Hyphae application: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
