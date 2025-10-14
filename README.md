# Hyphae

A modern Python project built with Poetry.

## Project Structure

```
hyphae/
├── hyphae/
│   ├── __init__.py
│   └── main.py
├── tests/
│   └── __init__.py
├── pyproject.toml
├── README.md
└── .gitignore
```

## Development

### Prerequisites

- Python 3.8+
- Poetry

### Installation

1. Install Poetry if you haven't already:
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. Install dependencies:
   ```bash
   poetry install
   ```

3. Activate the virtual environment:
   ```bash
   poetry shell
   ```

### Development Tools

This project uses:
- **Black** for code formatting
- **isort** for import sorting
- **flake8** for linting
- **mypy** for type checking
- **pytest** for testing

### Running the Project

```bash
poetry run python -m hyphae.main
```

### Testing

```bash
poetry run pytest
```

### Code Quality

Format code:
```bash
poetry run black .
poetry run isort .
```

Lint code:
```bash
poetry run flake8
poetry run mypy .