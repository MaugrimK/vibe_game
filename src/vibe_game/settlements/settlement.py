"""Settlement entity and management functions."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from vibe_game.economy.resources import Faction
from vibe_game.exceptions import InsufficientResourcesError, InvalidPositionError
from vibe_game.zones.zones import Zone

if TYPE_CHECKING:
    from vibe_game.map.map import Map
    from vibe_game.settlements.components import Component


# Settlement upgrade constants
MAX_UPGRADE_LEVEL = 5
UPGRADE_COST = 500  # Flat cost for all upgrade levels


def calculate_upgrade_cost(settlement: "Settlement") -> int:
    """Calculate gold cost to upgrade settlement to next level.

    Returns a flat cost of 500 gold for all levels.

    Args:
        settlement: The settlement to calculate upgrade cost for

    Returns:
        Gold cost to upgrade to the next level (always 500)
    """
    return UPGRADE_COST


@dataclass
class Settlement:
    """Represents a town or city that produces resources and supports military units.

    Attributes:
        id: Unique identifier
        name: Display name
        position: Map coordinates (x, y)
        owner: Owning faction
        upgrade_level: 1-5, affects component slots and zone radii
        components: List of installed components
    """

    id: str
    name: str
    position: tuple[int, int]
    owner: Faction
    upgrade_level: int
    components: list["Component"] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate settlement attributes."""
        if not (1 <= self.upgrade_level <= 5):
            raise ValueError("upgrade_level must be between 1 and 5")

    @property
    def component_slots(self) -> int:
        """Number of component slots based on upgrade level.

        Formula: 2 slots at level 1, +1 slot per level
        """
        return 1 + self.upgrade_level

    @property
    def zone_of_supply_radius(self) -> int:
        """Radius of Zone of Supply (ZoS) in tiles.

        Formula: 3 + (level - 1) * 1
        """
        return 2 + self.upgrade_level

    @property
    def zone_of_population_radius(self) -> int:
        """Radius of Zone of Population (ZoP) in tiles.

        Formula: 5 + (level - 1) * 2
        """
        return 3 + self.upgrade_level * 2


def build_settlement(
    faction: Faction, position: tuple[int, int], name: str, game_map: "Map", cost: int = 500
) -> Settlement:
    """Build a new settlement at the specified position.

    Args:
        faction: Faction building the settlement
        position: Map coordinates (x, y)
        name: Settlement name
        game_map: Game map for validation
        cost: Gold cost (default 500)

    Returns:
        The newly created settlement

    Raises:
        InvalidPositionError: If position is invalid or within ZoP
        InsufficientResourcesError: If not enough gold
    """
    # Validate position is within map bounds
    x, y = position
    if not (0 <= x < game_map.width and 0 <= y < game_map.height):
        raise InvalidPositionError(f"Position {position} is out of map bounds")

    # Check sufficient gold
    if faction.resources["gold"].stockpile < cost:
        gold_available = faction.resources["gold"].stockpile
        raise InsufficientResourcesError(
            f"Insufficient gold to build settlement (need {cost}, have {gold_available})"
        )

    # Check ZoP constraint - cannot build within another friendly settlement's Zone of Population
    for existing_settlement in faction.settlements:
        # Create ZoP zone for the existing settlement
        zop_zone = Zone(
            center=existing_settlement.position,
            radius=existing_settlement.zone_of_population_radius,
            zone_type="ZoP",
            owner_id=faction.id,
        )

        # Check if new position is within the ZoP
        if position in zop_zone.affected_tiles:
            raise InvalidPositionError(
                f"Cannot build settlement at {position}: within Zone of Population "
                f"of existing settlement '{existing_settlement.name}' "
                f"at {existing_settlement.position}"
            )

    # Deduct cost
    faction.resources["gold"].stockpile -= cost

    # Create settlement
    settlement = Settlement(
        id=f"settlement_{len(faction.settlements) + 1}",
        name=name,
        position=position,
        owner=faction,
        upgrade_level=1,
    )

    # Add to faction
    faction.settlements.append(settlement)

    # Update tile occupancy
    tile = game_map.get_tile(x, y)
    if tile:
        tile.occupant = settlement

    return settlement


def upgrade_settlement(settlement: Settlement, faction: Faction, cost: int = 300) -> None:
    """Upgrade a settlement to the next level.

    Args:
        settlement: Settlement to upgrade
        faction: Faction owning the settlement
        cost: Gold cost (default 300)

    Raises:
        ValueError: If settlement is at max level
        InsufficientResourcesError: If not enough gold
    """
    # Validate not at max level
    if settlement.upgrade_level >= 5:
        raise ValueError("Settlement is already at max level (5)")

    # Check sufficient gold
    if faction.resources["gold"].stockpile < cost:
        gold_available = faction.resources["gold"].stockpile
        raise InsufficientResourcesError(
            f"Insufficient gold to upgrade settlement (need {cost}, have {gold_available})"
        )

    # Deduct cost
    faction.resources["gold"].stockpile -= cost

    # Increment level
    settlement.upgrade_level += 1

    # Component slots and zone radii are automatically updated via properties
