"""Custom exceptions for the game engine.

This module defines all custom exceptions used throughout the game engine,
providing clear error types for different failure scenarios.
"""


class GameError(Exception):
    """Base exception for all game errors."""

    pass


class InsufficientResourcesError(GameError):
    """Raised when an operation requires more resources than available.

    Examples:
        - Building a settlement without enough gold
        - Recruiting a company without sufficient resources
        - Upgrading a settlement with insufficient funds
    """

    pass


class InvalidPositionError(GameError):
    """Raised when an entity is placed at an invalid map position.

    Examples:
        - Position outside map bounds
        - Position on impassable terrain
        - Position already occupied
        - Settlement too close to another settlement (ZoP violation)
    """

    pass


class InvalidStateError(GameError):
    """Raised when an operation is attempted on an entity in an invalid state.

    Examples:
        - Attaching a hero that is not available
        - Detaching a hero that is not attached
        - Resurrecting a hero that is not dead
        - Combat between companies from the same faction
    """

    pass


class ConfigurationError(GameError):
    """Raised when configuration files are invalid or cannot be loaded.

    Examples:
        - YAML parse errors
        - Missing required fields
        - Invalid data types
        - File not found
    """

    pass


class SupportLimitExceededError(InsufficientResourcesError):
    """Raised when recruiting a company would exceed the faction's support limit.

    This is a specialized case of resource insufficiency where the
    limiting factor is the faction's support capacity rather than gold.
    """

    pass
