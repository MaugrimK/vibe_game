"""Economy module: Resource and Faction entities."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vibe_game.settlements.settlement import Settlement
    from vibe_game.units.company import Company


@dataclass
class Resource:
    """Represents one of the five resource types in the game.

    Attributes:
        type: One of ["gold", "wood", "stone", "iron", "mana"]
        stockpile: Current accumulated amount (only meaningful for gold)
        production_rate: Units produced per tick
        consumption_rate: Units consumed per tick (upkeep)
    """

    type: str
    stockpile: int
    production_rate: int
    consumption_rate: int

    def __post_init__(self) -> None:
        """Validate resource values."""
        if self.production_rate < 0:
            raise ValueError("production_rate must be >= 0")
        if self.consumption_rate < 0:
            raise ValueError("consumption_rate must be >= 0")
        # Note: stockpile can be negative for gold (deficit spending)


@dataclass
class Faction:
    """Represents a player (human or AI) in the game.

    Attributes:
        id: Unique identifier
        name: Display name
        is_ai: Whether this faction is AI-controlled
        resources: Dict of resource_type -> Resource
        settlements: List of controlled settlements
        companies: List of fielded companies
    """

    id: str
    name: str
    is_ai: bool
    resources: dict[str, Resource] = field(default_factory=dict)
    settlements: list["Settlement"] = field(default_factory=list)
    companies: list["Company"] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Initialize default resources if not provided."""
        if not self.resources:
            # Initialize all 5 resource types with defaults
            self.resources = {
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            }

    @property
    def support_limit(self) -> int:
        """Calculate maximum number of companies from settlements.

        Returns:
            Sum of support contribution from all settlement components
        """
        return sum(
            sum(component.support_contribution for component in settlement.components)
            for settlement in self.settlements
        )
