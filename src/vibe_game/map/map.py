"""Map representation and spatial operations."""

import math

from vibe_game.map.tile import Tile


class Map:
    """Represents the game world as a tile-based grid.

    Attributes:
        width: Map width in tiles
        height: Map height in tiles
        tiles: 2D array of Tile objects [x][y]
        resource_nodes: Dictionary mapping (x, y) positions to resource types
    """

    def __init__(self, width: int, height: int) -> None:
        """Initialize a map with the specified dimensions.

        Args:
            width: Map width in tiles (must be > 0)
            height: Map height in tiles (must be > 0)

        Raises:
            ValueError: If width or height is not positive
        """
        if width <= 0 or height <= 0:
            raise ValueError("Map width and height must be positive")

        self.width = width
        self.height = height
        self.resource_nodes: dict[tuple[int, int], str] = {}

        # Initialize tiles as 2D array [x][y]
        # Default terrain is plains
        self.tiles: list[list[Tile]] = [
            [Tile(x=x, y=y, terrain_type="plains") for y in range(height)] for x in range(width)
        ]

    def get_tile(self, x: int, y: int) -> Tile | None:
        """Get tile at the specified coordinates.

        Args:
            x: X coordinate
            y: Y coordinate

        Returns:
            Tile object if coordinates are valid, None otherwise
        """
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.tiles[x][y]
        return None


def calculate_distance(pos1: tuple[int, int], pos2: tuple[int, int]) -> float:
    """Calculate Euclidean distance between two positions.

    Args:
        pos1: First position as (x, y) tuple
        pos2: Second position as (x, y) tuple

    Returns:
        Euclidean distance between the two positions
    """
    x1, y1 = pos1
    x2, y2 = pos2
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
