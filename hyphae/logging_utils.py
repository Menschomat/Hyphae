import logging


def setup_logging() -> None:
    """Sets up logging configuration to output to hyphae_error.log."""
    logging.basicConfig(
        filename="hyphae_error.log",
        level=logging.DEBUG,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        filemode="a",
    )


# Call setup_logging immediately so it's configured when imported
setup_logging()
