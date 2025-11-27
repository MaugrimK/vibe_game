"""Production and economy update functions."""

from vibe_game.economy.resources import Faction


def calculate_resource_shortfall(faction: Faction) -> dict[str, int]:
    """Calculate resource shortfall when consumption exceeds production.

    Args:
        faction: The faction to calculate shortfall for

    Returns:
        Dict mapping resource_type -> shortfall amount (consumption - production)
        Only includes resources with shortfall > 0
    """
    shortfall = {}
    # Check secondary resources (not gold)
    for resource_type in ["wood", "stone", "iron", "mana"]:
        resource = faction.resources[resource_type]
        deficit = resource.consumption_rate - resource.production_rate
        if deficit > 0:
            shortfall[resource_type] = deficit
    return shortfall


def update_economy(faction: Faction) -> None:
    """Update faction economy for one tick.

    Updates all resource stockpiles based on production and consumption rates.
    Applies shortfall penalty to gold income when secondary resources are insufficient.

    Args:
        faction: The faction to update

    Side Effects:
        - Updates resource stockpiles
        - Applies shortfall penalty to gold income
    """
    # Calculate shortfall penalty (FR-004)
    shortfall = calculate_resource_shortfall(faction)
    shortfall_penalty = sum(shortfall.values()) * 1  # 1 gold per unit shortfall

    # Update gold (zero-floored like other resources)
    gold_resource = faction.resources["gold"]
    gold_income = gold_resource.production_rate - gold_resource.consumption_rate
    gold_resource.stockpile = max(0, gold_resource.stockpile + gold_income - shortfall_penalty)

    # Update secondary resource stockpiles
    for resource_type in ["wood", "stone", "iron", "mana"]:
        resource = faction.resources[resource_type]
        net_production = resource.production_rate - resource.consumption_rate
        resource.stockpile = max(0, resource.stockpile + net_production)  # Don't go negative
