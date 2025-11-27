# Vibe Game - Core Game Systems

A turn-based strategy game featuring economy, settlement, and combat systems.

![](gameplay.gif)

## Technologies

Python 3.12+ • pygame-ce • pydantic • pytest • mypy • ruff

## Overview

This project implements foundational game systems, including:

- Resource and economy management
- Settlement and component systems
- Company-based military units
- Zone mechanics (ZoC, ZoS, ZoP)
- Deterministic combat resolution
- Hero mechanics
- AI opponent behavior
- Data-driven configuration

## Quick Start

### Prerequisites

- Python 3.12 or higher
- [uv](https://github.com/astral-sh/uv) package manager

### Setup

```bash
# Create virtual environment
uv venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# or
.venv\Scripts\activate  # On Windows

# Install dependencies
uv pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Running Tests

```bash
pytest
```

### Code Quality

```bash
# Run ruff linter
ruff check .

# Run ruff formatter
ruff format .

# Run pre-commit hooks manually
pre-commit run --all-files
```

## Documentation

See CODEBASE_SUMMARY.md for a complete overview of the project structure and architecture.

## Project Structure

```
vibe_game/
├── src/vibe_game/      # Main source code
│   ├── economy/        # Resource tracking and production
│   ├── settlements/    # Settlement and component systems
│   ├── units/          # Companies, units, and heroes
│   ├── zones/          # Zone of Control/Supply/Population
│   ├── combat/         # Combat resolution engine
│   ├── map/            # Tile-based map system
│   ├── ai/             # AI opponent behavior
│   ├── game_loop/      # Game state management
│   ├── config/         # Configuration loading
│   └── cli/            # Command-line interface
├── tests/              # Test suite
│   ├── unit/           # Unit tests
│   ├── integration/    # Integration tests
│   └── contract/       # Configuration contract tests
└── data/               # Game configuration files
    ├── units/          # Unit definitions
    ├── components/     # Component definitions
    ├── maps/           # Map definitions
    └── game_rules.yaml # Game rules configuration

```


## License

This is a hobby project for educational purposes.