"""Zone mechanics for Vibe Game game.

This module implements Zone of Control (ZoC), Zone of Supply (ZoS), and
Zone of Population (ZoP) calculations and interactions.

Performance optimizations:
- Zone caching: Zones are cached based on (center, radius) to avoid recalculation
- Cache invalidation: Caches are invalidated when entities move or upgrade
- Spatial indexing: Grid-based spatial index for efficient overlap detection
"""

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vibe_game.game_loop.game_state import GameState
    from vibe_game.map.map import Map
    from vibe_game.units.company import Company

# Global zone cache: {(center_x, center_y, radius): [list of tiles]}
_zone_cache: dict[tuple[int, int, int], list[tuple[int, int]]] = {}

# Spatial index for efficient zone overlap detection
# Grid-based: divides map into cells, each cell contains list of zones
_SPATIAL_GRID_SIZE = 10  # Size of each grid cell
_spatial_index: dict[tuple[int, int], list] = {}  # {(grid_x, grid_y): [zones]}


@dataclass
class Zone:
    """Represents a spatial influence area (ZoC, ZoS, or ZoP).

    Attributes:
        center: Center position (x, y) of the zone
        radius: Zone radius in tiles
        zone_type: Type of zone ("ZoC", "ZoS", or "ZoP")
        owner_id: ID of the faction that owns this zone
        affected_tiles: Cached list of tiles within zone radius
    """

    center: tuple[int, int]
    radius: int
    zone_type: str
    owner_id: str
    affected_tiles: list[tuple[int, int]] = field(init=False)

    def __post_init__(self) -> None:
        """Validate zone parameters and calculate affected tiles."""
        if self.radius <= 0:
            raise ValueError("radius must be positive")

        if self.zone_type not in ["ZoC", "ZoS", "ZoP"]:
            raise ValueError("zone_type must be one of: ZoC, ZoS, ZoP")

        # Calculate affected tiles on creation
        self.affected_tiles = calculate_zone(center=self.center, radius=self.radius)


def calculate_zone(
    center: tuple[int, int],
    radius: int,
    map_width: int | None = None,
    map_height: int | None = None,
) -> list[tuple[int, int]]:
    """Calculate all tiles within a circular zone.

    Uses Euclidean distance to determine which tiles fall within the zone radius.
    Optionally clamps results to map boundaries.

    Performance: Results are cached based on (center, radius) key to avoid
    recalculation. Cache can be invalidated using invalidate_zone_cache().

    Args:
        center: Center position (x, y) of the zone
        radius: Zone radius in tiles
        map_width: Optional map width for boundary clamping
        map_height: Optional map height for boundary clamping

    Returns:
        List of (x, y) tile coordinates within the zone
    """
    cx, cy = center
    cache_key = (cx, cy, radius)

    # Check cache first (only if no map bounds specified, as bounds affect results)
    if map_width is None and map_height is None:
        if cache_key in _zone_cache:
            return _zone_cache[cache_key].copy()

    tiles_in_zone = []

    # Calculate search bounds
    min_x = cx - radius
    max_x = cx + radius
    min_y = cy - radius
    max_y = cy + radius

    # Apply map bounds if provided
    if map_width is not None:
        min_x = max(0, min_x)
        max_x = min(map_width - 1, max_x)

    if map_height is not None:
        min_y = max(0, min_y)
        max_y = min(map_height - 1, max_y)

    # Check each tile in the bounding box
    for x in range(min_x, max_x + 1):
        for y in range(min_y, max_y + 1):
            distance = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            if distance <= radius:
                tiles_in_zone.append((x, y))

    # Cache result if no map bounds were specified
    if map_width is None and map_height is None:
        _zone_cache[cache_key] = tiles_in_zone.copy()

    return tiles_in_zone


def invalidate_zone_cache(center: tuple[int, int] | None = None, radius: int | None = None) -> None:
    """Invalidate cached zone calculations.

    Args:
        center: If provided, only invalidate zones at this position
        radius: If provided (with center), only invalidate zone with this radius
                If None, invalidate all zones at the center position

    Examples:
        >>> invalidate_zone_cache()  # Clear entire cache
        >>> invalidate_zone_cache(center=(10, 10))  # Clear all zones at (10, 10)
        >>> invalidate_zone_cache(center=(10, 10), radius=5)  # Clear specific zone
    """
    global _zone_cache

    if center is None:
        # Clear entire cache
        _zone_cache.clear()
    elif radius is None:
        # Clear all zones at this center position
        cx, cy = center
        keys_to_remove = [key for key in _zone_cache if key[0] == cx and key[1] == cy]
        for key in keys_to_remove:
            del _zone_cache[key]
    else:
        # Clear specific zone
        cx, cy = center
        cache_key = (cx, cy, radius)
        if cache_key in _zone_cache:
            del _zone_cache[cache_key]


def get_cache_stats() -> dict[str, int]:
    """Get zone cache statistics for monitoring and debugging.

    Returns:
        Dictionary with cache statistics:
        - cached_zones: Number of zones currently cached
        - total_tiles: Total number of tiles across all cached zones
    """
    total_tiles = sum(len(tiles) for tiles in _zone_cache.values())
    return {"cached_zones": len(_zone_cache), "total_tiles": total_tiles}


def _get_grid_cells_for_zone(zone: Zone) -> list[tuple[int, int]]:
    """Get all grid cells that a zone overlaps.

    Args:
        zone: Zone to calculate grid cells for

    Returns:
        List of (grid_x, grid_y) cell coordinates
    """
    cx, cy = zone.center
    radius = zone.radius

    # Calculate bounding box in world coordinates
    min_x = cx - radius
    max_x = cx + radius
    min_y = cy - radius
    max_y = cy + radius

    # Convert to grid coordinates
    min_grid_x = min_x // _SPATIAL_GRID_SIZE
    max_grid_x = max_x // _SPATIAL_GRID_SIZE
    min_grid_y = min_y // _SPATIAL_GRID_SIZE
    max_grid_y = max_y // _SPATIAL_GRID_SIZE

    # Collect all grid cells
    cells = []
    for gx in range(min_grid_x, max_grid_x + 1):
        for gy in range(min_grid_y, max_grid_y + 1):
            cells.append((gx, gy))

    return cells


def add_zone_to_spatial_index(zone: Zone) -> None:
    """Add a zone to the spatial index for fast overlap queries.

    Args:
        zone: Zone to add to the index
    """
    grid_cells = _get_grid_cells_for_zone(zone)

    for cell in grid_cells:
        if cell not in _spatial_index:
            _spatial_index[cell] = []
        if zone not in _spatial_index[cell]:
            _spatial_index[cell].append(zone)


def remove_zone_from_spatial_index(zone: Zone) -> None:
    """Remove a zone from the spatial index.

    Args:
        zone: Zone to remove from the index
    """
    grid_cells = _get_grid_cells_for_zone(zone)

    for cell in grid_cells:
        if cell in _spatial_index:
            if zone in _spatial_index[cell]:
                _spatial_index[cell].remove(zone)
            # Clean up empty cells
            if not _spatial_index[cell]:
                del _spatial_index[cell]


def clear_spatial_index() -> None:
    """Clear the entire spatial index."""
    global _spatial_index
    _spatial_index.clear()


def get_nearby_zones(zone: Zone) -> list[Zone]:
    """Get all zones that might overlap with the given zone using spatial index.

    This is a fast pre-filter that returns potential overlaps. Use check_zone_overlap()
    for precise overlap detection.

    Args:
        zone: Zone to find nearby zones for

    Returns:
        List of zones that are in the same grid cells (potential overlaps)
    """
    grid_cells = _get_grid_cells_for_zone(zone)
    nearby_zones: set[Zone] = set()

    for cell in grid_cells:
        if cell in _spatial_index:
            nearby_zones.update(_spatial_index[cell])

    # Remove the query zone itself if present
    nearby_zones.discard(zone)

    return list(nearby_zones)


def check_zone_overlap(zone1: Zone, zone2: Zone) -> bool:
    """Check if two zones have any overlapping tiles.

    Args:
        zone1: First zone
        zone2: Second zone

    Returns:
        True if zones share at least one tile, False otherwise
    """
    # Convert affected_tiles to sets for efficient intersection
    tiles1 = set(zone1.affected_tiles)
    tiles2 = set(zone2.affected_tiles)

    # Check if there's any intersection
    return bool(tiles1 & tiles2)


def get_entities_in_zone(zone: Zone, game_map: "Map") -> list:
    """Find all entities (companies or settlements) within a zone.

    Args:
        zone: Zone to search within
        game_map: Game map containing entities

    Returns:
        List of entities (Company or Settlement) found in the zone
    """
    entities = []

    for x, y in zone.affected_tiles:
        tile = game_map.get_tile(x, y)
        if tile and tile.occupant:
            entities.append(tile.occupant)

    return entities


def is_company_in_friendly_zos(company: "Company", game_state: "GameState") -> bool:
    """Check if a company is within a friendly Zone of Supply.

    Args:
        company: Company to check
        game_state: Current game state

    Returns:
        True if company is within a friendly settlement's ZoS, False otherwise
    """

    # Get the company's faction
    company_faction = company.owner

    # Check all friendly settlements
    for settlement in company_faction.settlements:
        # Calculate distance from settlement to company
        sx, sy = settlement.position
        cx, cy = company.position
        distance = math.sqrt((sx - cx) ** 2 + (sy - cy) ** 2)

        # Check if within ZoS radius
        if distance <= settlement.zone_of_supply_radius:
            return True

    return False
