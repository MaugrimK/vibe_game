"""Component entity and management functions."""

from dataclasses import dataclass

from vibe_game.config.loader import ComponentConfig
from vibe_game.economy.resources import Faction
from vibe_game.exceptions import InsufficientResourcesError
from vibe_game.settlements.settlement import Settlement


@dataclass
class Component:
    """Represents a building or structure installed in a settlement.

    Attributes:
        type: Component type identifier (e.g., "market", "mine", "barracks")
        name: Display name
        cost_gold: Gold cost to build
        production: Resources produced per turn (e.g., {"gold": 10, "wood": 5})
        support_contribution: Number of companies this component can support
        build_time: Number of turns to construct (0 = instant)
    """

    type: str
    name: str
    cost_gold: int
    production: dict[str, int]
    support_contribution: int
    build_time: int = 0

    @classmethod
    def from_config(cls, config: ComponentConfig) -> "Component":
        """Create a Component from a ComponentConfig.

        Args:
            config: ComponentConfig instance

        Returns:
            New Component instance
        """
        return cls(
            type=config.type,
            name=config.name,
            cost_gold=config.cost_gold,
            production=config.production.copy(),
            support_contribution=config.support_contribution,
            build_time=config.build_time,
        )


def add_component(
    settlement: Settlement,
    faction: Faction,
    component_type: str,
    component_name: str,
    cost_gold: int,
    production: dict[str, int],
    support_contribution: int,
    build_time: int = 0,
) -> Component:
    """Add a component to a settlement.

    Args:
        settlement: Settlement to add component to
        faction: Faction owning the settlement
        component_type: Component type identifier
        component_name: Display name
        cost_gold: Gold cost
        production: Production dict
        support_contribution: Support contribution
        build_time: Build time in turns

    Returns:
        The newly created component

    Raises:
        ValueError: If no available slots or component already exists
        InsufficientResourcesError: If not enough gold
    """
    # Check available slots
    if len(settlement.components) >= settlement.component_slots:
        raise ValueError(
            f"No available component slots in {settlement.name} "
            f"({len(settlement.components)}/{settlement.component_slots})"
        )

    # Check if component type already exists in this settlement
    existing_types = {comp.type for comp in settlement.components}
    if component_type in existing_types:
        raise ValueError(
            f"Component type '{component_type}' already exists in {settlement.name}. "
            "Cannot build duplicate components."
        )

    # Check sufficient gold
    if faction.resources["gold"].stockpile < cost_gold:
        raise InsufficientResourcesError(
            f"Insufficient gold to build {component_name} "
            f"(need {cost_gold}, have {faction.resources['gold'].stockpile})"
        )

    # Deduct cost
    faction.resources["gold"].stockpile -= cost_gold

    # Create component
    component = Component(
        type=component_type,
        name=component_name,
        cost_gold=cost_gold,
        production=production,
        support_contribution=support_contribution,
        build_time=build_time,
    )

    # Add to settlement
    settlement.components.append(component)

    # Update faction resource production rates
    for resource_type, amount in production.items():
        if resource_type in faction.resources:
            faction.resources[resource_type].production_rate += amount

    return component
