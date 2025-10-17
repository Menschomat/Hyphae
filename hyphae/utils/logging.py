import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from textual.app import App


def setup_logging() -> None:
    """Sets up logging configuration to output to hyphae_error.log."""
    logging.basicConfig(
        filename="hyphae.log",
        level=logging.DEBUG,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        filemode="a",
    )


def notify(app: "App", message: str, bell: bool = False) -> None:
    """Notify the user with a message and optionally ring the bell."""
    if bell:
        app.bell()
    app.notify(message, severity="warning")
