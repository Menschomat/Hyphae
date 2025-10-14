"""Main module for the Hyphae project."""

import sys
import argparse
from typing import Optional

from hyphae.app import run_app


def main() -> int:
    """Main entry point for the application.
    
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    parser = argparse.ArgumentParser(description="Hyphae - Git-Based Chat System")
    parser.add_argument(
        "--tui", 
        action="store_true", 
        help="Launch Textual TUI interface (default)"
    )
    parser.add_argument(
        "--cli", 
        action="store_true", 
        help="Use command-line interface"
    )
    parser.add_argument(
        "--version", 
        action="store_true", 
        help="Show version information"
    )
    
    args = parser.parse_args()
    
    if args.version:
        print(f"Hyphae version: {__import__('hyphae').__version__}")
        return 0
    
    if args.cli:
        # CLI mode (placeholder for future implementation)
        print("CLI mode selected - feature coming soon!")
        print("For now, please use --tui for the Textual interface")
        return 0
    
    # Default to TUI mode
    try:
        run_app()
        return 0
    except KeyboardInterrupt:
        print("\nHyphae application terminated by user")
        return 0
    except Exception as e:
        print(f"Error running Hyphae application: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())