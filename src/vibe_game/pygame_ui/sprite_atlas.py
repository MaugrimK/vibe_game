"""Sprite atlas for loading and caching sprite assets.

Manages sprite loading from disk with fallback to colored rectangles
when sprite files are not available.
"""

from pathlib import Path
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    pass


class SpriteAtlas:
    """Manages loading and caching of sprite assets.

    Attributes:
        sprites: Dictionary mapping sprite keys to pygame surfaces
        fallback_enabled: Whether to use fallback colored rectangles
        tile_size: Size of tiles in pixels
    """

    # Fallback colors (RGB)
    FALLBACK_COLORS = {
        "plains": (144, 238, 144),  # Light green
        "forest": (34, 139, 34),  # Dark green
        "mountain": (128, 128, 128),  # Gray
        "water": (65, 105, 225),  # Blue
        "settlement_player": (0, 0, 255),  # Blue
        "settlement_opponent": (255, 0, 0),  # Red
        "company_player": (100, 149, 237),  # Light blue
        "company_opponent": (255, 69, 0),  # Red-orange
    }

    def __init__(self, tile_size: int = 32, fallback_enabled: bool = True):
        """Initialize sprite atlas.

        Args:
            tile_size: Size of tiles in pixels (default: 32)
            fallback_enabled: Enable fallback to colored rectangles (default: True)
        """
        self.sprites: dict[str, pygame.Surface] = {}
        self.fallback_enabled = fallback_enabled
        self.tile_size = tile_size

        # Try to load sprites from assets directory
        self._load_sprites()

    def _load_sprites(self) -> None:
        """Load sprite assets from disk.

        Attempts to load from assets/ directory.
        Falls back to colored rectangles if assets not found.
        """
        assets_dir = Path("assets/sprites")

        # Terrain sprites
        terrain_types = ["plains", "forest", "mountain", "water"]
        for terrain in terrain_types:
            sprite_path = assets_dir / "terrain" / f"{terrain}.png"
            if sprite_path.exists():
                self.sprites[terrain] = self._load_sprite_file(sprite_path)
            else:
                self.sprites[terrain] = self._create_fallback_sprite(terrain)

        # Entity sprites
        entity_types = [
            "settlement_player",
            "settlement_opponent",
            "company_player",
            "company_opponent",
        ]
        for entity in entity_types:
            sprite_path = assets_dir / "entities" / f"{entity}.png"
            if sprite_path.exists():
                self.sprites[entity] = self._load_sprite_file(sprite_path)
            else:
                self.sprites[entity] = self._create_fallback_sprite(entity)

    def _load_sprite_file(self, path: Path) -> pygame.Surface:
        """Load a sprite from file.

        Args:
            path: Path to sprite file

        Returns:
            Loaded pygame surface, scaled to tile_size
        """
        surface = pygame.image.load(str(path))
        # Scale to tile size
        return pygame.transform.scale(surface, (self.tile_size, self.tile_size))

    def _create_fallback_sprite(self, sprite_type: str) -> pygame.Surface:
        """Create a fallback colored rectangle sprite.

        Args:
            sprite_type: Type of sprite (e.g., "plains", "settlement_player")

        Returns:
            Pygame surface with solid color
        """
        color = self.FALLBACK_COLORS.get(sprite_type, (255, 0, 255))  # Magenta default
        surface = pygame.Surface((self.tile_size, self.tile_size))
        surface.fill(color)
        return surface

    def get_sprite(self, sprite_type: str, faction: str | None = None) -> pygame.Surface:
        """Get a sprite by type and faction.

        Args:
            sprite_type: Type of sprite ("plains", "settlement", "company", etc.)
            faction: Faction ID for entities (used to determine player vs opponent)

        Returns:
            Pygame surface for the sprite
        """
        # For terrain, return directly
        if sprite_type in ["plains", "forest", "mountain", "water"]:
            return self.sprites.get(sprite_type, self._create_fallback_sprite(sprite_type))

        # For entities, determine player vs opponent
        if sprite_type in ["settlement", "company"]:
            if faction is not None:
                # Assume faction "player" or "faction_0" is player
                is_player = faction in ["player", "faction_0", "0"]
                key = f"{sprite_type}_player" if is_player else f"{sprite_type}_opponent"
                return self.sprites.get(key, self._create_fallback_sprite(key))

        # Fallback
        return self._create_fallback_sprite(sprite_type)

    def load_sprite(self, sprite_type: str, name: str) -> pygame.Surface:
        """Load a specific sprite by type and name.

        Args:
            sprite_type: Type of sprite ("terrain", "entity")
            name: Name of sprite file (without extension)

        Returns:
            Pygame surface for the sprite
        """
        assets_dir = Path("assets/sprites")
        sprite_path = assets_dir / sprite_type / f"{name}.png"

        if sprite_path.exists():
            return self._load_sprite_file(sprite_path)
        else:
            return self._create_fallback_sprite(name)
