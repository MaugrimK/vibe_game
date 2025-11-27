"""Tile representation for the game map."""

from dataclasses import dataclass
from typing import Any


@dataclass
class Tile:
    """Represents a single tile on the game map.

    Attributes:
        x: X coordinate on the map
        y: Y coordinate on the map
        terrain_type: Type of terrain (plains, forest, mountain, water)
        passable: Whether units can move through this tile
        resource_node: Optional resource type available at this tile
        occupant: Optional entity (Settlement or Company) occupying this tile
    """

    x: int
    y: int
    terrain_type: str
    passable: bool = True
    resource_node: str | None = None
    occupant: Any | None = None  # Will be Union[Settlement, Company] once those are defined

    def __post_init__(self) -> None:
        """Set passable flag based on terrain type."""
        # Water tiles are not passable
        if self.terrain_type == "water":
            self.passable = False
