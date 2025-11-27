"""Camera system for viewport management.

Handles panning via keyboard input, coordinate transformations,
and boundary clamping.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class Camera:
    """Manages viewport position for map rendering.

    Attributes:
        x: World X position of camera (in tiles)
        y: World Y position of camera (in tiles)
        viewport_width: Width of viewport in pixels
        viewport_height: Height of viewport in pixels
        zoom: Zoom level (1.0 = normal, 0.5 = zoomed out, 2.0 = zoomed in)
    """

    # Zoom constraints
    MIN_ZOOM = 0.5
    MAX_ZOOM = 2.0
    ZOOM_STEP = 0.1

    # Dimetric projection constants (2:1 aspect ratio)
    TILE_WIDTH = 64  # Width of diamond tile in pixels
    TILE_HEIGHT = 32  # Height of diamond tile in pixels

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        viewport_width: int = 1280,
        viewport_height: int = 720,
        zoom: float = 1.0,
    ):
        """Initialize camera.

        Args:
            x: Starting world X position
            y: Starting world Y position
            viewport_width: Width of viewport in pixels
            viewport_height: Height of viewport in pixels
            zoom: Starting zoom level (default: 1.0)
        """
        self.x = x
        self.y = y
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height
        self.zoom = zoom

    def pan(self, dx: float, dy: float) -> None:
        """Pan the camera by the given delta.

        Args:
            dx: Change in X position (in tiles)
            dy: Change in Y position (in tiles)
        """
        self.x += dx
        self.y += dy

    def clamp_to_bounds(self, map_width: int, map_height: int, tile_size: int) -> None:
        """Clamp camera position to map boundaries.

        Ensures the camera cannot pan to show off-map areas.
        Calculates the viewport extents in world space and determines
        the valid range for camera position to keep the map visible.

        Args:
            map_width: Width of map in tiles
            map_height: Height of map in tiles
            tile_size: Size of one tile in pixels (unused for dimetric, kept for compatibility)
        """
        # Get the four viewport corners in screen space
        corners = [
            (0, 0),  # Top-left
            (self.viewport_width, 0),  # Top-right
            (self.viewport_width, self.viewport_height),  # Bottom-right
            (0, self.viewport_height),  # Bottom-left
        ]

        # Convert corners to world coordinates
        world_corners = [self.screen_to_world_dimetric(sx, sy) for sx, sy in corners]

        # Find the bounds of the visible area in world space
        min_world_x = min(wx for wx, _ in world_corners)
        max_world_x = max(wx for wx, _ in world_corners)
        min_world_y = min(wy for _, wy in world_corners)
        max_world_y = max(wy for _, wy in world_corners)

        # Calculate offset from camera position to viewport edges
        # These offsets depend only on viewport size and zoom
        offset_min_x = min_world_x - self.x
        offset_max_x = max_world_x - self.x
        offset_min_y = min_world_y - self.y
        offset_max_y = max_world_y - self.y

        # Calculate zoom-dependent margin to keep corner/edge tiles visible
        # Base margin: 6.0 tiles for 800px viewport at max zoom (2.0)
        # Scale margin proportionally for different viewport sizes
        # At other zoom levels: margin = base_margin * (MAX_ZOOM / zoom)
        # When zoomed out, more world space needs more margin in tiles
        reference_viewport_width = 800.0  # Small screen viewport width
        base_margin_for_reference = 6.0
        viewport_scale = self.viewport_width / reference_viewport_width
        base_margin_at_max_zoom = base_margin_for_reference * viewport_scale
        margin = base_margin_at_max_zoom * (self.MAX_ZOOM / self.zoom)

        min_camera_x = -offset_min_x - margin
        max_camera_x = map_width - offset_max_x + margin

        # Clamp camera X to valid range
        if max_camera_x < min_camera_x:
            # Viewport is larger than map - center the camera
            self.x = (min_camera_x + max_camera_x) / 2
        else:
            self.x = max(min_camera_x, min(self.x, max_camera_x))

        # Calculate valid camera range for Y axis
        min_camera_y = -offset_min_y - margin
        max_camera_y = map_height - offset_max_y + margin

        # Clamp camera Y to valid range
        if max_camera_y < min_camera_y:
            # Viewport is larger than map - center the camera
            self.y = (min_camera_y + max_camera_y) / 2
        else:
            self.y = max(min_camera_y, min(self.y, max_camera_y))

    def set_zoom(self, zoom_level: float) -> None:
        """Set the zoom level.

        Args:
            zoom_level: Desired zoom level (clamped to MIN_ZOOM and MAX_ZOOM)
        """
        self.zoom = max(self.MIN_ZOOM, min(zoom_level, self.MAX_ZOOM))

    def zoom_in(self) -> None:
        """Zoom in by one step."""
        self.set_zoom(self.zoom + self.ZOOM_STEP)

    def zoom_out(self) -> None:
        """Zoom out by one step."""
        self.set_zoom(self.zoom - self.ZOOM_STEP)

    def world_to_screen_dimetric(self, world_x: float, world_y: float) -> tuple[int, int]:
        """Convert world coordinates to dimetric screen coordinates.

        Returns the CENTER POINT of the diamond tile in screen space.

        Args:
            world_x: World X coordinate (in tiles)
            world_y: World Y coordinate (in tiles)

        Returns:
            Tuple of (screen_x, screen_y) in pixels representing the center of the diamond
        """
        # Apply camera offset (subtract camera position to get relative position)
        rel_x = world_x - self.x
        rel_y = world_y - self.y

        # Apply dimetric transformation
        screen_x = (rel_x - rel_y) * (self.TILE_WIDTH / 2) * self.zoom
        screen_y = (rel_x + rel_y) * (self.TILE_HEIGHT / 2) * self.zoom

        # Add offset so tiles start fully visible from origin
        # Offset by half tile height to account for diamond top corner
        screen_x += self.TILE_WIDTH / 2 * self.zoom
        screen_y += self.TILE_HEIGHT / 2 * self.zoom

        return int(screen_x), int(screen_y)

    def screen_to_world_dimetric(self, screen_x: int, screen_y: int) -> tuple[float, float]:
        """Convert dimetric screen coordinates to world coordinates.

        Args:
            screen_x: Screen X coordinate in pixels
            screen_y: Screen Y coordinate in pixels

        Returns:
            Tuple of (world_x, world_y) in tiles
        """
        # Remove the offset we added in world_to_screen_dimetric
        adjusted_x = screen_x - self.TILE_WIDTH / 2 * self.zoom
        adjusted_y = screen_y - self.TILE_HEIGHT / 2 * self.zoom

        # Reverse zoom
        norm_x = adjusted_x / self.zoom
        norm_y = adjusted_y / self.zoom

        # Apply inverse dimetric transformation
        world_x = (norm_x / (self.TILE_WIDTH / 2) + norm_y / (self.TILE_HEIGHT / 2)) / 2
        world_y = (norm_y / (self.TILE_HEIGHT / 2) - norm_x / (self.TILE_WIDTH / 2)) / 2

        # Apply camera offset
        world_x += self.x
        world_y += self.y

        return world_x, world_y

    def get_tile_at_screen_pos_dimetric(
        self, screen_x: int, screen_y: int, map_width: int, map_height: int
    ) -> tuple[int, int] | None:
        """Get tile coordinates at screen position using proper diamond hit testing.

        In dimetric view, tiles overlap visually. This method checks candidates in
        front-to-back render order to select the topmost visible tile.

        Args:
            screen_x: Screen X coordinate in pixels
            screen_y: Screen Y coordinate in pixels
            map_width: Map width in tiles
            map_height: Map height in tiles

        Returns:
            Tuple of (tile_x, tile_y) if click is in a diamond, None otherwise
        """
        # Get approximate world coordinates
        world_x, world_y = self.screen_to_world_dimetric(screen_x, screen_y)

        # Check candidate tiles around the click (the click could be in any of these)
        # We need to check a wider area to account for overlapping diamonds
        candidates = []
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                tile_x = int(world_x) + dx
                tile_y = int(world_y) + dy
                # Skip out of bounds tiles
                if tile_x < 0 or tile_x >= map_width or tile_y < 0 or tile_y >= map_height:
                    continue
                candidates.append((tile_x, tile_y))

        # Sort candidates in reverse render order (front-to-back)
        # Tiles are rendered in order of (y + x, y), so reverse that for clicking
        candidates_sorted = sorted(
            candidates, key=lambda tile: (tile[1] + tile[0], tile[1]), reverse=True
        )

        # Test each candidate to see if click is inside its diamond
        # Return the first match (which will be the frontmost tile)
        for tile_x, tile_y in candidates_sorted:
            # Get diamond corners for this tile
            center_x, center_y = self.world_to_screen_dimetric(tile_x, tile_y)
            half_width = self.TILE_WIDTH / 2 * self.zoom
            half_height = self.TILE_HEIGHT / 2 * self.zoom

            # Diamond corners (top, right, bottom, left)
            corners = [
                (center_x, center_y - half_height),  # Top
                (center_x + half_width, center_y),  # Right
                (center_x, center_y + half_height),  # Bottom
                (center_x - half_width, center_y),  # Left
            ]

            # Check if click is inside this diamond using point-in-polygon test
            if self._point_in_polygon(screen_x, screen_y, corners):
                return (tile_x, tile_y)

        return None

    @staticmethod
    def _point_in_polygon(x: float, y: float, polygon: list[tuple[float, float]]) -> bool:
        """Test if a point is inside a diamond polygon.

        Uses a cross-product based approach which is more reliable for convex polygons
        like diamonds in dimetric projection.

        Args:
            x: Point X coordinate
            y: Point Y coordinate
            polygon: List of (x, y) tuples defining polygon vertices
                (expected: 4 corners of diamond)

        Returns:
            True if point is inside polygon, False otherwise
        """

        # For a convex polygon, a point is inside if it's on the same side of all edges
        # Using cross product to determine which side of each edge the point is on
        def sign(
            p1: tuple[float, float], p2: tuple[float, float], p3: tuple[float, float]
        ) -> float:
            """Calculate the cross product to determine orientation."""
            return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])

        # Check all edges of the polygon
        n = len(polygon)
        if n < 3:
            return False

        # Get the sign for the first edge
        first_sign = sign((x, y), polygon[0], polygon[n - 1])

        # Check all other edges have consistent sign
        for i in range(n - 1):
            current_sign = sign((x, y), polygon[i + 1], polygon[i])
            # If signs have different polarity (one positive, one negative), point is outside
            if first_sign * current_sign < 0:
                return False

        return True
