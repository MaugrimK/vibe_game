"""Unit entity - individual soldiers within companies.

Units are the building blocks of companies. Each unit has combat stats (attack, defense),
health points, upkeep costs, and experience. Units are created from UnitConfig definitions.
"""

from dataclasses import dataclass, field

from vibe_game.config.loader import UnitConfig


@dataclass
class Unit:
    """Represents an individual soldier within a company.

    Attributes:
        type: Unit type identifier (e.g., "militia", "knight")
        name: Display name for the unit
        category: Unit category (infantry, cavalry, archer, specialty, support, hero)
        max_health: Maximum health points
        _health: Current health points (private, use health property)
        attack: Attack rating
        defense: Defense rating
        upkeep: Resource consumption per turn (dict of resource type to amount)
        _experience: Experience points (private, use experience property)
    """

    type: str
    name: str
    category: str
    max_health: int
    _health: int = field(init=False)
    attack: int
    defense: int
    upkeep: dict[str, int] = field(default_factory=dict)
    _experience: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        """Initialize health to max_health and validate invariants."""
        self._health = self.max_health
        self._experience = 0

    @property
    def health(self) -> int:
        """Current health points (clamped between 0 and max_health)."""
        return self._health

    @health.setter
    def health(self, value: int) -> None:
        """Set health, clamping between 0 and max_health."""
        self._health = max(0, min(value, self.max_health))

    @property
    def experience(self) -> int:
        """Current experience points (cannot be negative)."""
        return self._experience

    @experience.setter
    def experience(self, value: int) -> None:
        """Set experience, clamping to minimum of 0."""
        self._experience = max(0, value)

    @classmethod
    def from_config(cls, config: UnitConfig) -> "Unit":
        """Create a Unit from a UnitConfig.

        Args:
            config: UnitConfig instance defining the unit's base stats

        Returns:
            New Unit instance with stats from config

        Example:
            >>> config = UnitConfig(
            ...     type="militia",
            ...     name="Militia",
            ...     category="infantry",
            ...     max_health=100,
            ...     attack=10,
            ...     defense=8,
            ...     upkeep={"wood": 1, "iron": 1}
            ... )
            >>> unit = Unit.from_config(config)
            >>> unit.health
            100
        """
        return cls(
            type=config.type,
            name=config.name,
            category=config.category,
            max_health=config.max_health,
            attack=config.attack,
            defense=config.defense,
            upkeep=config.upkeep.copy(),  # Copy to avoid shared dict references
        )

    def is_alive(self) -> bool:
        """Check if unit is still alive (health > 0).

        Returns:
            True if unit has health remaining, False otherwise
        """
        return self.health > 0

    def take_damage(self, damage: int) -> None:
        """Apply damage to the unit, reducing health.

        Args:
            damage: Amount of damage to apply (must be >= 0)
        """
        if damage < 0:
            raise ValueError(f"Damage must be non-negative, got {damage}")
        self.health = self.health - damage

    def heal(self, amount: int) -> None:
        """Heal the unit, increasing health up to max_health.

        Args:
            amount: Amount of health to restore (must be >= 0)
        """
        if amount < 0:
            raise ValueError(f"Heal amount must be non-negative, got {amount}")
        self.health = self.health + amount

    def gain_experience(self, amount: int) -> None:
        """Increase unit experience.

        Args:
            amount: Amount of experience to gain (must be >= 0)
        """
        if amount < 0:
            raise ValueError(f"Experience gain must be non-negative, got {amount}")
        self.experience = self.experience + amount

    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Unit(type='{self.type}', name='{self.name}', "
            f"health={self.health}/{self.max_health}, "
            f"attack={self.attack}, defense={self.defense})"
        )
