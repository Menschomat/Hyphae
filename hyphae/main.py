"""Main module for the Hyphae project."""

import sys


def main() -> int:
    """Main entry point for the application.
    
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    print("Hello from Hyphae!")
    print(f"Version: {__import__('hyphae').__version__}")
    return 0


if __name__ == "__main__":
    sys.exit(main())