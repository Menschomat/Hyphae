"""Main module for the Hyphae project."""

import argparse
import logging
import sys

from hyphae.app import run_app
from hyphae.config import get_repo_path
from hyphae.logging_utils import setup_logging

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
