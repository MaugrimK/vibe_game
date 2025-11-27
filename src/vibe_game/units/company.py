"""Company entity - military units.

Companies are the primary military entities in the game. Each company consists of:
- Up to 6 units

Companies have experience and Zone of Control (ZoC).
"""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from vibe_game.config.loader import UnitConfig
from vibe_game.exceptions import (
    InsufficientResourcesError,
    InvalidPositionError,
    SupportLimitExceededError,
)
from vibe_game.units.unit import Unit

if TYPE_CHECKING:
    from vibe_game.economy.resources import Faction
    from vibe_game.map.map import Map
    from vibe_game.settlements.settlement import Settlement


@dataclass
class Company:
    """Represents a military company with units.

    Attributes:
        id: Unique identifier for this company
        position: Map coordinates (x, y)
        owner_id: Faction ID that owns this company
        units: List of units (up to 6)
        experience: Company-level experience points
    """

    id: str
    position: tuple[int, int]
    owner_id: str
    units: list[Unit] = field(default_factory=list)
    experience: int = 0
    _owner: Optional["Faction"] = field(default=None, init=False, repr=False)

    # Default ZoC configuration (will be loaded from game rules in practice)
    _ZOC_BASE_RADIUS: int = 3

    def __post_init__(self) -> None:
        """Validate company composition after initialization."""
        # Must have at least 1 unit
        if not self.units:
            raise ValueError("Company must have at least 1 unit")

        # Cannot exceed 6 units
        if len(self.units) > 6:
            raise ValueError(f"Company cannot exceed 6 units, got {len(self.units)}")

    @property
    def owner(self) -> "Faction":
        """Get the faction that owns this company.

        Returns:
            Faction object that owns this company (resolved from game_state)
        """
        # This will be resolved from game_state when needed
        # For now, we'll cache the owner reference when set
        if self._owner is not None:
            return self._owner
        # If not cached, we need to find it in game_state
        # For testing purposes, we'll raise an error if not set
        raise ValueError("Company owner not set. Use set_owner() or resolve from game_state")

    def set_owner(self, faction: "Faction") -> None:
        """Set the owner faction for this company.

        Args:
            faction: Faction that owns this company
        """
        self._owner = faction

    @property
    def zone_of_control_radius(self) -> int:
        """Calculate Zone of Control radius.

        Returns:
            ZoC radius in tiles
        """
        return self._ZOC_BASE_RADIUS

    def get_total_attack(self) -> int:
        """Calculate total attack power of the company.

        Returns:
            Sum of attack values from all units
        """
        return sum(unit.attack for unit in self.units)

    def get_total_defense(self) -> int:
        """Calculate total defense of the company.

        Returns:
            Sum of defense values from all units
        """
        return sum(unit.defense for unit in self.units)

    def get_total_upkeep(self) -> dict[str, int]:
        """Calculate total resource upkeep for the company.

        Returns:
            Dictionary mapping resource types to total upkeep amounts
        """
        upkeep: dict[str, int] = {}

        for unit in self.units:
            for resource_type, amount in unit.upkeep.items():
                upkeep[resource_type] = upkeep.get(resource_type, 0) + amount

        return upkeep

    def get_all_units(self) -> list[Unit]:
        """Get all units in the company.

        Returns:
            List of all units
        """
        return self.units

    def is_destroyed(self) -> bool:
        """Check if company is destroyed (all units dead).

        A company is destroyed when all units die.

        Returns:
            True if all units are dead, False otherwise
        """
        return all(not unit.is_alive() for unit in self.units)

    def get_total_health_percentage(self) -> float:
        """Calculate average health percentage across all units.

        Returns:
            Average health as percentage (0.0 to 1.0)
        """
        all_units = self.get_all_units()
        if not all_units:
            return 0.0

        total_health = sum(unit.health for unit in all_units)
        max_health = sum(unit.max_health for unit in all_units)

        if max_health == 0:
            return 0.0

        return total_health / max_health

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"Company(id='{self.id}', position={self.position}, units={len(self.units)})"


# Company generation counter for unique IDs
_company_counter = 0


def _find_empty_spawn_position(
    center: tuple[int, int], game_map: "Map", max_search_radius: int = 5
) -> tuple[int, int] | None:
    """Find an empty, passable position near a center point.

    Searches in expanding rings around the center position to find a valid tile
    that is not occupied, not a settlement, passable, and not water/mountain.

    Args:
        center: Center position (x, y) to search around
        game_map: Game map to search in
        max_search_radius: Maximum search radius in tiles (default: 5)

    Returns:
        Valid spawn position (x, y), or None if no valid position found
    """
    from vibe_game.settlements.settlement import Settlement

    center_x, center_y = center

    # Search in expanding rings from radius 1 to max_search_radius
    for radius in range(1, max_search_radius + 1):
        # Check all tiles at this radius
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                # Only check tiles at the edge of this ring (optimization)
                if abs(dx) != radius and abs(dy) != radius:
                    continue

                x = center_x + dx
                y = center_y + dy

                # Check if position is within bounds
                if x < 0 or x >= game_map.width or y < 0 or y >= game_map.height:
                    continue

                tile = game_map.get_tile(x, y)
                if tile is None:
                    continue

                # Check if tile is valid for spawning
                # Must be passable, not occupied, not water, not mountain
                if not tile.passable:
                    continue

                if tile.terrain_type in ("water", "mountain"):
                    continue

                # Check if tile is occupied (by company or settlement)
                if tile.occupant is not None:
                    # Allow spawning near settlements, but not ON settlements or companies
                    if isinstance(tile.occupant, Settlement):
                        continue
                    # If it's a company, skip this tile
                    continue

                # Found a valid position!
                return (x, y)

    # No valid position found within search radius
    return None


def recruit_company(
    faction: "Faction",
    settlement: "Settlement",
    composition: dict[str, list[str]],
    unit_configs: dict[str, UnitConfig],
    game_map: "Map",
    recruitment_cost: int | None = None,
) -> Company:
    """Recruit a new company at a settlement.

    Args:
        faction: Faction recruiting the company
        settlement: Settlement where company is recruited
        composition: Dict with key "units" mapping to list of unit type IDs
        unit_configs: Dict mapping unit type IDs to UnitConfig objects
        game_map: Game map (for tile occupancy, future use)
        recruitment_cost: Optional override for recruitment cost (defaults to calculated cost)

    Returns:
        Newly created Company

    Raises:
        SupportLimitExceededError: If support limit reached
        ValueError: If invalid composition
        InsufficientResourcesError: If faction lacks gold for recruitment

    Example:
        >>> composition = {
        ...     "units": ["swordsman", "swordsman", "swordsman"]
        ... }
        >>> company = recruit_company(faction, settlement, composition, unit_configs, game_map)
    """
    # Validate support limit not reached (FR-012)
    if len(faction.companies) >= faction.support_limit:
        raise SupportLimitExceededError(
            f"Support limit reached ({faction.support_limit}). "
            "Cannot recruit more companies without increasing support capacity."
        )

    # Extract composition
    unit_types = composition.get("units", [])

    if not unit_types:
        raise ValueError("Company composition must include at least one unit")

    # Validate slot limits
    if isinstance(unit_types, str):
        unit_types = [unit_types]

    if len(unit_types) > 6:
        raise ValueError(f"Company cannot exceed 6 units, got {len(unit_types)}")

    # Calculate recruitment cost if not provided
    if recruitment_cost is None:
        # Base cost: 50 gold per unit (simple model for now)
        recruitment_cost = len(unit_types) * 50

    # Check sufficient gold
    if faction.resources["gold"].stockpile < recruitment_cost:
        raise InsufficientResourcesError(
            f"Insufficient gold to recruit company. "
            f"Required: {recruitment_cost}, Available: {faction.resources['gold'].stockpile}"
        )

    # Deduct gold
    faction.resources["gold"].stockpile -= recruitment_cost

    # Create units from configs
    units = []
    for unit_type in unit_types:
        if unit_type not in unit_configs:
            raise ValueError(f"Unit type '{unit_type}' not found in unit_configs")
        units.append(Unit.from_config(unit_configs[unit_type]))

    # Generate unique company ID
    global _company_counter
    _company_counter += 1
    company_id = f"company_{faction.id}_{_company_counter}"

    # Find an empty position near the settlement for the company
    spawn_position = _find_empty_spawn_position(settlement.position, game_map)
    if spawn_position is None:
        raise InvalidPositionError(
            f"No valid spawn position found near settlement at {settlement.position}. "
            "All nearby tiles are occupied or impassable."
        )

    # Create company
    company = Company(
        id=company_id,
        position=spawn_position,
        owner_id=faction.id,
        units=units,
    )

    # Add to faction
    faction.companies.append(company)

    # Update resource consumption rates (unit upkeep)
    upkeep = company.get_total_upkeep()
    for resource_type, amount in upkeep.items():
        if resource_type in faction.resources:
            faction.resources[resource_type].consumption_rate += amount

    # Update map tile occupancy
    tile = game_map.get_tile(*company.position)
    if tile:
        tile.occupant = company

    return company


def move_company(company: Company, target_position: tuple[int, int], game_map: "Map") -> None:
    """Move a company to a new position on the map.

    Args:
        company: Company to move
        target_position: Target (x, y) coordinates
        game_map: Game map

    Raises:
        InvalidPositionError: If target position is invalid
            (out of bounds, not passable, or occupied)

    Example:
        >>> move_company(company, (15, 20), game_map)
    """
    target_x, target_y = target_position

    # Validate target position is within map bounds
    if target_x < 0 or target_x >= game_map.width or target_y < 0 or target_y >= game_map.height:
        raise InvalidPositionError(
            f"Target position {target_position} is out of bounds "
            f"(map size: {game_map.width}x{game_map.height})"
        )

    # Get target tile
    target_tile = game_map.get_tile(target_x, target_y)

    if target_tile is None:
        raise InvalidPositionError(f"Target position {target_position} is invalid")

    # Validate tile is passable
    if not target_tile.passable:
        raise InvalidPositionError(
            f"Target position {target_position} is not passable "
            f"(terrain: {target_tile.terrain_type})"
        )

    # Validate tile is not occupied
    if target_tile.occupant is not None:
        raise InvalidPositionError(
            f"Target position {target_position} is occupied by {target_tile.occupant}"
        )

    # Clear old position
    old_x, old_y = company.position
    old_tile = game_map.get_tile(old_x, old_y)
    if old_tile and old_tile.occupant == company:
        old_tile.occupant = None

    # Update company position
    company.position = target_position

    # Update new position
    target_tile.occupant = company
