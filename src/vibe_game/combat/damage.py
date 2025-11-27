"""Damage calculation for combat resolution.

This module implements the combat damage formulas:
- Base damage calculation (attack - defense)
- Random variance (using seeded RNG)
- Casualty determination
"""

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vibe_game.units.unit import Unit


def calculate_damage(
    attacker_unit: "Unit",
    defender_unit: "Unit",
    rng: random.Random,
) -> int:
    """Calculate damage dealt by an attacker to a defender.

    Formula:
        base_damage = attacker.attack - defender.defense
        final_damage = max(1, base_damage * (1 + random_variance))

    Args:
        attacker_unit: The attacking unit
        defender_unit: The defending unit
        rng: Random number generator for variance

    Returns:
        Damage dealt (minimum 1)
    """
    # Base damage
    base_damage = attacker_unit.attack - defender_unit.defense

    # Random variance (+/- 10%)
    variance = rng.uniform(-0.1, 0.1)

    # Final damage (minimum 1)
    final_damage = base_damage * (1.0 + variance)
    return max(1, int(final_damage))
