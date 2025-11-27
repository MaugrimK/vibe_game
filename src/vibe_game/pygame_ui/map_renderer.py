"""Map renderer for converting game state to sprite-based rendering.

Renders terrain tiles and entities (settlements, companies) to the screen
based on camera position.
"""

from typing import TYPE_CHECKING

import pygame

from vibe_game.pygame_ui.camera import Camera
from vibe_game.pygame_ui.sprite_atlas import SpriteAtlas

if TYPE_CHECKING:
    from vibe_game.interface.game_interface import GameInterface
    from vibe_game.map.map import Map
    from vibe_game.map.tile import Tile


class MapRenderer:
    """Converts game map state into sprite-based rendering using dimetric projection.

    Attributes:
        sprite_atlas: Sprite atlas for loading sprites
        tile_size: Size of tiles in pixels
        grid_visible: Whether grid borders are visible
    """

    def __init__(self, sprite_atlas: SpriteAtlas, tile_size: int = 32):
        """Initialize map renderer.

        Args:
            sprite_atlas: Sprite atlas for loading sprites
            tile_size: Size of tiles in pixels (default: 32)
        """
        self.sprite_atlas = sprite_atlas
        self.tile_size = tile_size
        self.grid_visible = True  # Grid visible by default

    def toggle_grid(self) -> None:
        """Toggle grid visibility on/off."""
        self.grid_visible = not self.grid_visible

    def is_grid_visible(self) -> bool:
        """Check if grid is currently visible.

        Returns:
            True if visible, False otherwise
        """
        return self.grid_visible

    def render(
        self, screen: pygame.Surface, camera: Camera, game_interface: "GameInterface"
    ) -> None:
        """Render the complete map with terrain and entities.

        Args:
            screen: Pygame surface to render to
            camera: Camera for viewport calculations
            game_interface: Game interface for accessing game state
        """
        map_dims = game_interface.get_map_dimensions()
        if map_dims is None:
            return

        # Dimetric: Interleaved rendering (terrain + entities sorted by depth)
        self._render_interleaved(screen, camera, game_interface)

        # Render grid borders (if enabled)
        if self.grid_visible:
            # Need to access map directly for grid rendering
            if game_interface.game_state.map is not None:
                self.render_grid(screen, camera, game_interface.game_state.map)

    def get_visible_tiles(self, camera: Camera, game_map: "Map") -> list[tuple[int, int]]:
        """Get list of tiles visible in the current camera viewport.

        Uses viewport culling for performance optimization.

        Args:
            camera: Camera for viewport calculations
            game_map: Game map

        Returns:
            List of (x, y) tile coordinates that are visible
        """
        return self._get_visible_tiles_dimetric(camera, game_map)

    def _is_in_viewport(self, world_x: int, world_y: int, camera: Camera, game_map: "Map") -> bool:
        """Check if a world coordinate is in the visible viewport.

        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            camera: Camera for viewport calculations
            game_map: Game map

        Returns:
            True if coordinate is visible, False otherwise
        """
        # Calculate visible tile range (accounting for zoom)
        effective_tile_size = self.tile_size * camera.zoom
        start_x = int(camera.x)
        start_y = int(camera.y)
        end_x = min(int(camera.x + camera.viewport_width / effective_tile_size) + 1, game_map.width)
        end_y = min(
            int(camera.y + camera.viewport_height / effective_tile_size) + 1, game_map.height
        )

        return start_x <= world_x < end_x and start_y <= world_y < end_y

    def render_grid(self, screen: pygame.Surface, camera: Camera, game_map: "Map") -> None:
        """Render grid borders around tiles.

        Args:
            screen: Pygame surface to render to
            camera: Camera for viewport calculations
            game_map: Game map
        """
        visible_tiles = self.get_visible_tiles(camera, game_map)
        grid_color = (64, 64, 64)  # Dark gray

        # Draw diamond outlines
        for world_x, world_y in visible_tiles:
            corners = self.get_tile_corners(world_x, world_y, camera)
            # Draw diamond outline: top→right→bottom→left→top
            pygame.draw.lines(screen, grid_color, closed=True, points=corners, width=1)

    def get_render_order(self, tiles: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """Sort tiles for back-to-front rendering in dimetric projection.

        Args:
            tiles: List of (x, y) tile coordinates

        Returns:
            Sorted list of tiles (back to front)
        """
        # Sort by (y + x, y) for correct depth ordering
        return sorted(tiles, key=lambda tile: (tile[1] + tile[0], tile[1]))

    def get_tile_corners(self, world_x: int, world_y: int, camera: Camera) -> list[tuple[int, int]]:
        """Get the four screen-space corners of a diamond tile.

        Args:
            world_x: World X coordinate
            world_y: World Y coordinate
            camera: Camera for viewport calculations

        Returns:
            List of [top, right, bottom, left] corners in screen coordinates
        """
        # Center of tile in screen space
        center_x, center_y = camera.world_to_screen_dimetric(world_x, world_y)

        # Half dimensions (affected by zoom)
        half_width = int(camera.TILE_WIDTH / 2 * camera.zoom)
        half_height = int(camera.TILE_HEIGHT / 2 * camera.zoom)

        return [
            (center_x, center_y - half_height),  # Top
            (center_x + half_width, center_y),  # Right
            (center_x, center_y + half_height),  # Bottom
            (center_x - half_width, center_y),  # Left
        ]

    def _get_visible_tiles_dimetric(self, camera: Camera, game_map: "Map") -> list[tuple[int, int]]:
        """Calculate visible tiles for dimetric viewport.

        Diamond tiles occupy more screen space than orthogonal tiles,
        so we need to check a larger area of the world grid.

        Args:
            camera: Camera for viewport calculations
            game_map: Game map

        Returns:
            List of (x, y) tile coordinates that are visible
        """
        # Convert viewport corners to world coordinates
        viewport_corners = [
            (0, 0),  # Top-left
            (camera.viewport_width, 0),  # Top-right
            (0, camera.viewport_height),  # Bottom-left
            (camera.viewport_width, camera.viewport_height),  # Bottom-right
        ]

        world_corners = [camera.screen_to_world_dimetric(sx, sy) for sx, sy in viewport_corners]

        # Find bounding box in world space
        min_x = int(min(wx for wx, wy in world_corners)) - 1
        max_x = int(max(wx for wx, wy in world_corners)) + 2
        min_y = int(min(wy for wx, wy in world_corners)) - 1
        max_y = int(max(wy for wx, wy in world_corners)) + 2

        # Clamp to map bounds
        min_x = max(0, min_x)
        max_x = min(game_map.width, max_x)
        min_y = max(0, min_y)
        max_y = min(game_map.height, max_y)

        # Return all tiles in bounding box
        visible = []
        for x in range(min_x, max_x):
            for y in range(min_y, max_y):
                visible.append((x, y))

        return visible

    def _render_interleaved(
        self, screen: pygame.Surface, camera: Camera, game_interface: "GameInterface"
    ) -> None:
        """Render terrain and entities interleaved in depth order for dimetric projection.

        Args:
            screen: Pygame surface to render to
            camera: Camera for viewport calculations
            game_interface: Game interface for accessing game state
        """
        from typing import Any

        if game_interface.game_state.map is None:
            return

        # Entity colors (semi-transparent overlays)
        entity_colors = {
            "settlement_player": (0, 0, 255, 180),  # Blue
            "settlement_opponent": (255, 0, 0, 180),  # Red
            "company_player": (100, 149, 237, 180),  # Light blue
            "company_opponent": (255, 69, 0, 180),  # Red-orange
        }

        # Collect all renderable items (terrain and entities)
        items: list[tuple[str, int, int, Any, tuple[int, int, int, int] | None]] = []

        # Add terrain tiles (use None for color)
        visible_tiles = self.get_visible_tiles(camera, game_interface.game_state.map)
        for world_x, world_y in visible_tiles:
            tile = game_interface.get_tile(world_x, world_y)
            if tile is not None:
                items.append(("terrain", world_x, world_y, tile, None))

        # Add entities (settlements and companies) with their colors
        for faction in game_interface.get_all_factions():
            is_player = not faction.is_ai
            settlement_color = (
                entity_colors["settlement_player"]
                if is_player
                else entity_colors["settlement_opponent"]
            )
            company_color = (
                entity_colors["company_player"] if is_player else entity_colors["company_opponent"]
            )

            for settlement in faction.settlements:
                world_x, world_y = settlement.position
                if self._is_in_viewport(world_x, world_y, camera, game_interface.game_state.map):
                    items.append(("settlement", world_x, world_y, settlement, settlement_color))

            for company in faction.companies:
                world_x, world_y = company.position
                if self._is_in_viewport(world_x, world_y, camera, game_interface.game_state.map):
                    items.append(("company", world_x, world_y, company, company_color))

        # Sort all items by depth order
        sorted_items = sorted(items, key=lambda item: (item[2] + item[1], item[2]))

        # Render in order
        for item in sorted_items:
            item_type = item[0]
            world_x, world_y = item[1], item[2]
            data = item[3]
            color = item[4]

            if item_type == "terrain":
                self._render_terrain_tile_dimetric(screen, camera, data, world_x, world_y)
            elif item_type in ("settlement", "company"):
                self._render_entity_tile_color_dimetric(screen, camera, world_x, world_y, color)

    def _render_terrain_tile_dimetric(
        self, screen: pygame.Surface, camera: Camera, tile: "Tile", world_x: int, world_y: int
    ) -> None:
        """Render a single terrain tile in dimetric projection.

        Renders terrain as a filled diamond polygon with the appropriate color.

        Args:
            screen: Pygame surface to render to
            camera: Camera for viewport calculations
            tile: Tile to render
            world_x: World X coordinate
            world_y: World Y coordinate
        """
        # Terrain colors (matching SpriteAtlas fallback colors)
        terrain_colors = {
            "plains": (144, 238, 144),  # Light green
            "forest": (34, 139, 34),  # Dark green
            "mountain": (128, 128, 128),  # Gray
            "water": (65, 105, 225),  # Blue
        }

        # Get terrain color
        color = terrain_colors.get(tile.terrain_type, (255, 0, 255))  # Magenta default

        # Get the four corners of the diamond tile
        corners = self.get_tile_corners(world_x, world_y, camera)

        # Draw filled diamond polygon
        pygame.draw.polygon(screen, color, corners)

    def _render_entity_tile_color_dimetric(
        self,
        screen: pygame.Surface,
        camera: Camera,
        world_x: int,
        world_y: int,
        color: tuple[int, int, int, int] | None,
    ) -> None:
        """Render a colored diamond overlay for an entity in dimetric projection.

        Args:
            screen: Pygame surface to render to
            camera: Camera for viewport calculations
            world_x: World X coordinate
            world_y: World Y coordinate
            color: RGBA color tuple for the overlay
        """
        if color is None:
            return

        # Get the four corners of the diamond tile
        corners = self.get_tile_corners(world_x, world_y, camera)

        # Create a surface to draw the semi-transparent diamond
        # Calculate bounding box
        min_x = min(c[0] for c in corners)
        max_x = max(c[0] for c in corners)
        min_y = min(c[1] for c in corners)
        max_y = max(c[1] for c in corners)

        width = max_x - min_x
        height = max_y - min_y

        if width <= 0 or height <= 0:
            return

        # Create surface with alpha channel
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)

        # Adjust corners relative to overlay surface
        adjusted_corners = [(c[0] - min_x, c[1] - min_y) for c in corners]

        # Draw filled diamond (polygon)
        pygame.draw.polygon(overlay, color, adjusted_corners)

        # Blit the overlay to the screen
        screen.blit(overlay, (min_x, min_y))
