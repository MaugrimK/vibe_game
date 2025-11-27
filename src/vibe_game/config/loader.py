"""Configuration file loading and validation using Pydantic.

This module provides Pydantic models for validating YAML configuration files
and functions for loading game data (units, components, maps, rules).
"""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator

from vibe_game.exceptions import ConfigurationError


class UnitConfig(BaseModel):
    """Configuration model for unit types.

    Attributes:
        type: Unique identifier for this unit type (e.g., "militia", "knight")
        name: Display name for the unit
        category: Unit category (infantry, cavalry, archer, specialty, support)
        max_health: Maximum health points (must be > 0)
        attack: Attack rating (must be >= 0)
        defense: Defense rating (must be >= 0)
        upkeep: Resource consumption per turn (dict of resource type to amount)
    """

    type: str
    name: str
    category: str
    max_health: int = Field(gt=0)
    attack: int = Field(ge=0)
    defense: int = Field(ge=0)
    upkeep: dict[str, int] = Field(default_factory=dict)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        """Validate that category is one of the allowed values."""
        valid_categories = {"infantry", "cavalry", "archer", "specialty", "support"}
        if v not in valid_categories:
            raise ValueError(
                f"Invalid category '{v}'. Must be one of: {', '.join(sorted(valid_categories))}"
            )
        return v


class ComponentConfig(BaseModel):
    """Configuration model for settlement components.

    Attributes:
        type: Unique identifier for this component type
        name: Display name for the component
        cost_gold: Gold cost to build (must be > 0)
        production: Resources produced per turn (dict of resource type to amount)
        support_contribution: Number of companies this component can support (>= 0)
        build_time: Number of turns to construct (0 = instant)
    """

    type: str
    name: str
    cost_gold: int = Field(gt=0)
    production: dict[str, int] = Field(default_factory=dict)
    support_contribution: int = Field(ge=0, default=0)
    build_time: int = Field(ge=0, default=0)


class ResourceNodeConfig(BaseModel):
    """Configuration for a resource node on the map."""

    position: tuple[int, int]
    resource_type: str


class StartingPositionConfig(BaseModel):
    """Configuration for faction starting positions."""

    faction: str
    position: tuple[int, int]


class MapConfig(BaseModel):
    """Configuration model for game maps.

    Attributes:
        width: Map width in tiles (must be > 0)
        height: Map height in tiles (must be > 0)
        terrain: 2D array of terrain types (must match width x height)
        resource_nodes: List of resource node positions and types
        starting_positions: List of faction starting positions
    """

    width: int = Field(gt=0)
    height: int = Field(gt=0)
    terrain: list[list[str]]
    resource_nodes: list[ResourceNodeConfig] = Field(default_factory=list)
    starting_positions: list[StartingPositionConfig] = Field(default_factory=list)


class EconomyRulesConfig(BaseModel):
    """Configuration for economy rules."""

    starting_gold: int = Field(default=1000, ge=0)
    starting_resources: dict[str, int] = Field(default_factory=dict)
    shortfall_penalty_multiplier: float = Field(default=0.5, ge=0.0, le=1.0)


class CombatRulesConfig(BaseModel):
    """Configuration for combat rules."""

    morale_threshold: int = Field(default=20, ge=0, le=100)
    base_morale: int = Field(default=100, ge=0, le=100)
    morale_loss_per_casualty: int = Field(default=10, ge=0)


class ZoneRulesConfig(BaseModel):
    """Configuration for zone mechanics."""

    zoc_base_radius: int = Field(default=3, gt=0)
    zos_base_radius: int = Field(default=5, gt=0)
    zop_base_radius: int = Field(default=8, gt=0)


class SettlementRulesConfig(BaseModel):
    """Configuration for settlement rules."""

    base_component_slots: int = Field(default=2, gt=0)
    slots_per_upgrade: int = Field(default=2, gt=0)
    max_upgrade_level: int = Field(default=5, gt=0)
    upgrade_costs: list[int] = Field(default_factory=lambda: [100, 250, 500, 1000, 2000])


class AIRulesConfig(BaseModel):
    """Configuration for AI behavior."""

    economy_boost_threshold: int = Field(default=500, ge=0)
    expansion_gold_threshold: int = Field(default=800, ge=0)
    expansion_safety_radius: float = Field(default=15.0, ge=0.0)
    military_buffer: int = Field(default=2, ge=0)
    attack_strength_ratio: float = Field(default=1.5, gt=1.0)


class GameRulesConfig(BaseModel):
    """Configuration model for game rules and constants.

    Attributes:
        economy: Economy-related rules
        combat: Combat-related rules
        zones: Zone mechanics rules
        settlements: Settlement rules
        ai: AI behavior rules
    """

    economy: EconomyRulesConfig = Field(default_factory=EconomyRulesConfig)
    combat: CombatRulesConfig = Field(default_factory=CombatRulesConfig)
    zones: ZoneRulesConfig = Field(default_factory=ZoneRulesConfig)
    settlements: SettlementRulesConfig = Field(default_factory=SettlementRulesConfig)
    ai: AIRulesConfig = Field(default_factory=AIRulesConfig)


def load_config(file_path: Path, model_class: type[BaseModel]) -> BaseModel:
    """Load and validate a YAML configuration file.

    Args:
        file_path: Path to the YAML configuration file
        model_class: Pydantic model class to validate against

    Returns:
        Validated configuration instance

    Raises:
        ConfigurationError: If file not found, YAML parsing fails, or validation fails
    """
    try:
        with open(file_path) as f:
            data = yaml.safe_load(f)
    except FileNotFoundError as e:
        raise ConfigurationError(f"Configuration file not found: {file_path}") from e
    except yaml.YAMLError as e:
        raise ConfigurationError(f"Failed to parse YAML file {file_path}: {e}") from e

    try:
        return model_class.model_validate(data)
    except Exception as e:
        raise ConfigurationError(f"Configuration validation failed for {file_path}: {e}") from e


def load_all_units(units_dir: Path) -> dict[str, UnitConfig]:
    """Load all unit configurations from a directory.

    Args:
        units_dir: Directory containing unit YAML files

    Returns:
        Dictionary mapping unit type to UnitConfig

    Raises:
        ConfigurationError: If loading fails or duplicate types found
    """
    units = {}

    if not units_dir.exists():
        raise ConfigurationError(f"Units directory not found: {units_dir}")

    for yaml_file in units_dir.glob("*.yaml"):
        try:
            with open(yaml_file) as f:
                data_list = yaml.safe_load(f)

            # Skip empty files
            if data_list is None:
                continue

            # Handle both single unit and list of units in a file
            if isinstance(data_list, dict):
                data_list = [data_list]

            for data in data_list:
                unit_config = UnitConfig.model_validate(data)

                if unit_config.type in units:
                    raise ConfigurationError(
                        f"Duplicate unit type '{unit_config.type}' found in {yaml_file}"
                    )

                units[unit_config.type] = unit_config

        except yaml.YAMLError as e:
            raise ConfigurationError(f"Failed to parse {yaml_file}: {e}") from e
        except Exception as e:
            raise ConfigurationError(f"Failed to load unit from {yaml_file}: {e}") from e

    return units


def load_all_components(components_dir: Path) -> dict[str, ComponentConfig]:
    """Load all component configurations from a directory.

    Args:
        components_dir: Directory containing component YAML files

    Returns:
        Dictionary mapping component type to ComponentConfig

    Raises:
        ConfigurationError: If loading fails or duplicate types found
    """
    components = {}

    if not components_dir.exists():
        raise ConfigurationError(f"Components directory not found: {components_dir}")

    for yaml_file in components_dir.glob("*.yaml"):
        try:
            with open(yaml_file) as f:
                data_list = yaml.safe_load(f)

            # Skip empty files
            if data_list is None:
                continue

            # Handle both single component and list of components in a file
            if isinstance(data_list, dict):
                data_list = [data_list]

            for data in data_list:
                component_config = ComponentConfig.model_validate(data)

                if component_config.type in components:
                    raise ConfigurationError(
                        f"Duplicate component type '{component_config.type}' found in {yaml_file}"
                    )

                components[component_config.type] = component_config

        except yaml.YAMLError as e:
            raise ConfigurationError(f"Failed to parse {yaml_file}: {e}") from e
        except Exception as e:
            raise ConfigurationError(f"Failed to load component from {yaml_file}: {e}") from e

    return components


def load_game_rules(rules_file: Path) -> GameRulesConfig:
    """Load game rules configuration from YAML file.

    Args:
        rules_file: Path to game_rules.yaml file

    Returns:
        GameRulesConfig object with validated rules

    Raises:
        FileNotFoundError: If rules file doesn't exist
        ValidationError: If rules file format is invalid
    """
    result = load_config(rules_file, GameRulesConfig)
    if not isinstance(result, GameRulesConfig):
        msg = f"Expected GameRulesConfig, got {type(result)}"
        raise TypeError(msg)
    return result


def load_map_from_yaml(map_file: Path) -> dict[str, Any]:
    """Load map configuration from a YAML file.

    This function loads terrain, resource nodes, and starting positions from a map
    configuration file. The format is more flexible than MapConfig and supports
    sparse terrain definitions.

    Args:
        map_file: Path to the map YAML configuration file

    Returns:
        Dictionary with map configuration including:
        - width: Map width in tiles
        - height: Map height in tiles
        - default_terrain: Default terrain type for all tiles
        - terrains: List of terrain definitions with x, y, and terrain type
        - resource_nodes: List of resource node definitions with x, y, and resource_type
        - starting_positions: Dictionary of faction starting positions

    Raises:
        ConfigurationError: If file not found, YAML parsing fails, or validation fails
    """
    try:
        with open(map_file) as f:
            data = yaml.safe_load(f)
    except FileNotFoundError as e:
        raise ConfigurationError(f"Map file not found: {map_file}") from e
    except yaml.YAMLError as e:
        raise ConfigurationError(f"Failed to parse map YAML file {map_file}: {e}") from e

    # Validate required fields
    if "width" not in data or "height" not in data:
        raise ConfigurationError(f"Map file {map_file} must specify 'width' and 'height'")

    return dict(data)
